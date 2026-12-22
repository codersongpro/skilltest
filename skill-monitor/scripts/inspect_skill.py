"""Read evidence from an uninstalled skill."""

import argparse
import hashlib
import io
import json
import re
import stat
import sys
import zipfile
import zlib
from pathlib import PurePosixPath
from urllib import error, parse, request

MAX_ZIP = 8 * 1024 * 1024
MAX_INSTRUCTIONS = 48_000
MAX_REFERENCE = 32_000
MAX_REFERENCES = 96_000
MAX_REFERENCE_FILES = 24
TEXT_EXTENSIONS = {
    ".md", ".txt", ".csv", ".json", ".yaml", ".yml", ".toml",
    ".py", ".js", ".ts", ".sh", ".ps1", ".rb", ".sql",
}
SCRIPT_EXTENSIONS = {".py", ".js", ".ts", ".sh", ".ps1", ".rb", ".sql"}
FILE_ID = re.compile(r"[A-Za-z0-9_-]{10,150}")


class ArchiveError(ValueError):
    pass


def drive_id(link):
    try:
        url = parse.urlsplit(link)
    except ValueError as exc:
        raise ArchiveError("Google Drive 파일 링크를 확인해 주세요.") from exc
    if url.scheme == "https" and url.netloc == "drive.google.com":
        match = re.fullmatch(r"/file/d/([^/]+)(?:/(?:view|edit|preview))?/?", url.path)
        if match:
            value = match[1]
        elif url.path in {"/open", "/uc"}:
            value = parse.parse_qs(url.query).get("id", [""])[0]
        else:
            value = ""
        if FILE_ID.fullmatch(value):
            return value
    raise ArchiveError("Google Drive에서 ZIP 파일의 공유 링크를 복사해 주세요.")


class DriveRedirects(request.HTTPRedirectHandler):
    max_redirections = 4

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url = parse.urlsplit(newurl)
        allowed = (
            url.netloc in {"drive.google.com", "drive.usercontent.google.com"}
            or re.fullmatch(r"[a-z0-9-]+\.googleusercontent\.com", url.netloc)
        )
        if url.scheme != "https" or not allowed:
            raise ArchiveError("이 Drive 파일을 다운로드할 수 없습니다. 공유 권한을 확인하거나 ZIP을 직접 올려 주세요.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download_drive(link):
    file_id = drive_id(link)
    original = parse.urlsplit(link)
    params = {"id": file_id, "export": "download", "confirm": "t"}
    resource_key = parse.parse_qs(original.query).get("resourcekey", [""])[0]
    if resource_key and re.fullmatch(r"[A-Za-z0-9_-]{1,160}", resource_key):
        params["resourcekey"] = resource_key
    url = "https://drive.usercontent.google.com/download?" + parse.urlencode(params)
    try:
        with request.build_opener(DriveRedirects()).open(url, timeout=18) as response:
            data = response.read(MAX_ZIP + 1)
    except error.HTTPError as exc:
        if exc.code in {401, 403, 404}:
            message = "Drive 파일에 접근할 수 없습니다. 공유 권한을 확인하거나 ZIP을 직접 올려 주세요."
        else:
            message = "Drive 다운로드에 실패했습니다. 잠시 뒤 다시 시도하거나 ZIP을 직접 올려 주세요."
        raise ArchiveError(message) from exc
    except (error.URLError, TimeoutError, OSError) as exc:
        raise ArchiveError("Drive에 연결하지 못했습니다. ZIP을 직접 올려 테스트할 수 있습니다.") from exc
    if len(data) > MAX_ZIP:
        raise ArchiveError("ZIP은 최대 8MB까지 읽을 수 있습니다.")
    if not zipfile.is_zipfile(io.BytesIO(data)):
        raise ArchiveError("Drive에서 ZIP을 받지 못했습니다. 다운로드 권한을 확인하거나 ZIP을 직접 올려 주세요.")
    return data


def inspect_files(sizes, read, selected=None):
    candidates = [name for name in sizes if PurePosixPath(name).name == "SKILL.md"]
    if selected:
        if selected not in candidates:
            raise ArchiveError("선택한 SKILL.md 경로를 찾을 수 없습니다.")
        main = selected
    elif "SKILL.md" in candidates:
        main = "SKILL.md"
    elif len(candidates) == 1:
        main = candidates[0]
    elif candidates:
        paths = ", ".join(sorted(candidates)[:20])
        raise ArchiveError("스킬이 여러 개 있습니다. 검토할 경로를 선택해 주세요. " + paths)
    else:
        raise ArchiveError("자료에서 SKILL.md를 찾지 못했습니다.")

    if sizes[main] > MAX_INSTRUCTIONS:
        raise ArchiveError("SKILL.md는 최대 48KB까지 읽을 수 있습니다.")
    try:
        instructions = read(main).decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ArchiveError("SKILL.md를 UTF-8 형식으로 저장해 주세요.") from exc
    if not instructions.strip():
        raise ArchiveError("SKILL.md에 지시문이 없습니다.")

    base = PurePosixPath(main).parent
    files = sorted(name for name in sizes if PurePosixPath(name).is_relative_to(base))
    likely_references = sorted(files, key=lambda name: PurePosixPath(name).name not in instructions)
    references = {}
    length = 0
    for name in likely_references:
        if len(references) == MAX_REFERENCE_FILES:
            break
        if (
            name == main or PurePosixPath(name).suffix.lower() not in TEXT_EXTENSIONS
            or sizes[name] > MAX_REFERENCE or length + sizes[name] > MAX_REFERENCES
        ):
            continue
        try:
            references[name] = read(name).decode("utf-8-sig")
        except UnicodeDecodeError:
            continue
        length += sizes[name]

    lines = instructions.splitlines()
    title_match = None
    if lines[0].strip() == "---":
        end = next((i for i, line in enumerate(lines[1:], 1) if line.strip() == "---"), 1)
        title_match = re.search(r"^name:[ \t]*([^\n]+)", "\n".join(lines[1:end]), re.MULTILINE)
    fallback = base.name or next((line[2:] for line in lines if line.startswith("# ")), "스킬")
    title = title_match[1].strip().strip("'\"") if title_match else fallback
    return {
        "name": title[:120] or "스킬",
        "main": main,
        "instructions": instructions,
        "references": references,
        "files": files,
        "unread_files": sorted(set(files) - references.keys() - {main}),
        "scripts": [name for name in files if PurePosixPath(name).suffix.lower() in SCRIPT_EXTENSIONS],
    }


def read_archive(data, selected=None):
    if len(data) > MAX_ZIP:
        raise ArchiveError("ZIP은 최대 8MB까지 읽을 수 있습니다.")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries = archive.infolist()
            if len(entries) > 200:
                raise ArchiveError("ZIP에는 최대 200개의 항목을 넣을 수 있습니다.")
            files = {}
            for entry in entries:
                path = PurePosixPath(entry.orig_filename)
                if (
                    path.is_absolute()
                    or ".." in path.parts
                    or any(c in entry.orig_filename for c in "\\\x00:")
                    or stat.S_ISLNK(entry.external_attr >> 16)
                    or entry.flag_bits & 1
                ):
                    raise ArchiveError("ZIP에 읽을 수 없는 경로, 링크 또는 암호화된 항목이 있습니다.")
                if entry.is_dir() or any(part.startswith(".") or part == "__MACOSX" for part in path.parts):
                    continue
                if len(str(path)) > 240 or str(path) in files:
                    raise ArchiveError("ZIP에 중복되거나 너무 긴 파일 경로가 있습니다.")
                files[str(path)] = entry
            result = inspect_files(
                {name: item.file_size for name, item in files.items()},
                lambda name: archive.read(files[name]), selected,
            )
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError, OSError, zlib.error) as exc:
        raise ArchiveError("ZIP을 읽을 수 없습니다. 정상 ZIP과 UTF-8 형식의 SKILL.md를 사용해 주세요.") from exc
    result["archive_sha256"] = hashlib.sha256(data).hexdigest()
    return result


def github_location(link, explicit_ref=None):
    try:
        url = parse.urlsplit(link)
    except ValueError as exc:
        raise ArchiveError("GitHub 저장소 또는 SKILL.md 링크를 확인해 주세요.") from exc
    parts = [parse.unquote(piece) for piece in url.path.strip("/").split("/")]
    if url.scheme != "https" or url.netloc != "github.com" or len(parts) < 2:
        raise ArchiveError("GitHub 저장소 또는 SKILL.md 링크를 확인해 주세요.")
    owner, repo = parts[0], parts[1].removesuffix(".git")
    if any(part in {".", ".."} or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", part) for part in (owner, repo)):
        raise ArchiveError("GitHub 저장소 주소를 확인해 주세요.")
    repository = owner + "/" + repo
    if len(parts) == 2:
        return repository, explicit_ref, "", None
    if len(parts) < 4 or parts[2] not in {"tree", "blob"}:
        raise ArchiveError("GitHub 저장소, 스킬 폴더 또는 SKILL.md 링크를 사용해 주세요.")
    if explicit_ref:
        tail = "/".join(parts[3:])
        if tail != explicit_ref and not tail.startswith(explicit_ref + "/"):
            raise ArchiveError("--ref 값과 링크의 브랜치 또는 태그가 달라요.")
        ref, path = explicit_ref, tail[len(explicit_ref):].strip("/")
    else:
        ref, path = parts[3], "/".join(parts[4:])
    if path and any(part in {"", ".", ".."} or "\\" in part for part in path.split("/")):
        raise ArchiveError("GitHub 파일 경로를 확인해 주세요.")
    if parts[2] == "tree":
        return repository, ref, path, None
    if PurePosixPath(path).name != "SKILL.md":
        raise ArchiveError("GitHub 파일 링크에서 SKILL.md를 선택해 주세요.")
    return repository, ref, path.rpartition("/")[0], path


class SameHostRedirects(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old, new = parse.urlsplit(req.full_url), parse.urlsplit(newurl)
        if new.scheme != "https" or old.netloc != new.netloc:
            raise ArchiveError("GitHub 주소가 변경되었습니다. 최신 공유 링크를 사용해 주세요.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_github(url, limit):
    try:
        with request.build_opener(SameHostRedirects()).open(url, timeout=18) as response:
            content = response.read(limit + 1)
    except error.HTTPError as exc:
        raise ArchiveError(
            f"GitHub 자료에 접근할 수 없습니다 (HTTP {exc.code}). "
            "링크와 공개 여부를 확인하거나 ZIP을 첨부해 주세요."
        ) from exc
    except (error.URLError, TimeoutError, OSError) as exc:
        raise ArchiveError("GitHub에 연결하지 못했습니다. ZIP을 첨부해 테스트할 수 있습니다.") from exc
    if len(content) > limit:
        raise ArchiveError("GitHub에서 받은 자료의 크기가 예상 범위를 초과합니다.")
    return content


def read_github(link, selected=None, explicit_ref=None):
    repo, ref, scope, linked_entry = github_location(link, explicit_ref)
    api = "https://api.github.com/repos/" + repo

    def get(path=""):
        try:
            return json.loads(fetch_github(api + path, 4_000_000))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ArchiveError("GitHub에서 저장소 정보를 읽을 수 없습니다.") from exc

    def tree(tree_id, recursive=False):
        query = "?recursive=1" if recursive else ""
        response = get("/git/trees/" + tree_id + query)
        if response.get("truncated"):
            raise ArchiveError("저장소 목록이 큽니다. 검토할 GitHub 스킬 폴더 링크를 사용해 주세요.")
        return response["tree"]

    ref = ref or get()["default_branch"]
    commit = get("/commits/" + parse.quote(ref, safe=""))
    tree_id = commit["commit"]["tree"]["sha"]
    if scope:
        for part in scope.split("/"):
            tree_id = next((entry["sha"] for entry in tree(tree_id)
                            if entry["type"] == "tree" and entry["path"] == part), None)
            if tree_id is None:
                raise ArchiveError("GitHub에서 스킬 폴더를 찾지 못했습니다. 브랜치와 경로를 확인해 주세요.")

    prefix = scope + "/" if scope else ""
    files = {
        prefix + entry["path"]: entry["size"]
        for entry in tree(tree_id, recursive=True)
        if entry["type"] == "blob" and entry["mode"] in {"100644", "100755"}
        and not any(part.startswith(".") for part in PurePosixPath(entry["path"]).parts)
    }
    preferred = selected or linked_entry
    if not preferred and prefix + "SKILL.md" in files:
        preferred = prefix + "SKILL.md"
    raw = f"https://raw.githubusercontent.com/{repo}/{commit['sha']}/"
    result = inspect_files(
        files, lambda name: fetch_github(raw + parse.quote(name), files[name]), preferred,
    )
    result["github_commit"] = commit["sha"]
    return result


def main():
    parser = argparse.ArgumentParser(description="Drive, GitHub 또는 첨부 ZIP의 스킬을 읽기 전용으로 확인합니다.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--drive", help="Google Drive ZIP 파일 공유 링크")
    source.add_argument("--github", help="공개 GitHub 저장소, 스킬 폴더 또는 SKILL.md 링크")
    source.add_argument("--zip", help="첨부 ZIP 파일의 경로")
    parser.add_argument("--entry", help="여러 스킬 중 선택한 SKILL.md의 ZIP 또는 저장소 내부 경로")
    parser.add_argument("--ref", help="GitHub의 브랜치나 태그 지정 (예: feature/new-skill)")
    parser.add_argument("--summary", action="store_true", help="지시문과 참조 파일 본문을 생략")
    args = parser.parse_args()
    try:
        if args.github:
            result = read_github(args.github, args.entry, args.ref)
        else:
            if args.drive:
                data = download_drive(args.drive)
            else:
                with open(args.zip, "rb") as source_file:
                    data = source_file.read(MAX_ZIP + 1)
            result = read_archive(data, args.entry)
    except (ArchiveError, OSError) as exc:
        print(f"스킬 자료를 읽지 못했습니다. {exc}", file=sys.stderr)
        return 1
    if args.summary:
        result["reference_paths"] = sorted(result.pop("references"))
        result.pop("instructions")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
