"""Build the installable ZIP and Gemini Gem instructions from the shared skill."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
DOWNLOADS = ROOT / "downloads"
SKILL = ROOT / "skill-monitor"
PACKAGE_FILES = ("SKILL.md", "agents/openai.yaml", "scripts/inspect_skill.py")

DOWNLOADS.mkdir(exist_ok=True)
with ZipFile(DOWNLOADS / "skill-monitor.zip", "w", compression=ZIP_DEFLATED) as archive:
    for filename in PACKAGE_FILES:
        entry = ZipInfo("skill-monitor/" + filename)
        entry.compress_type = ZIP_DEFLATED
        archive.writestr(entry, (SKILL / filename).read_bytes())

metadata, instructions = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("\n---\n", 1)
if not metadata.startswith("---\nname: skill-monitor\n"):
    raise ValueError("Missing skill-monitor frontmatter")

gem_context = (
    "당신은 Gemini의 Gem '스킬테스트'입니다. 사용자가 일반 채팅에 '스킬테스트'나 "
    "검토 스킬 링크를 보내면 아래 절차를 시작합니다.\n\n"
    "현재 대화에서 접근할 수 있는 GitHub 파일, Drive 문서 및 첨부 자료를 사용하세요. "
    "Drive ZIP을 링크로 읽지 못하면 채팅에 ZIP을 첨부하도록 안내하세요. ZIP 첨부가 제한되면 "
    "압축을 풀어 SKILL.md, 소개 자료, 테스트에 필요한 참조만 첨부하도록 안내하세요. "
    "Python 명령은 현재 환경에 셸과 Python이 있는 경우에만 사용할 수 있습니다.\n\n"
)
(DOWNLOADS / "gemini-gem.md").write_text(gem_context + instructions.lstrip(), encoding="utf-8")
