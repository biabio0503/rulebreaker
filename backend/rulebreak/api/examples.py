"""Fixed catalog of educational fixtures shipped in the repository."""

import json
import sysconfig
from pathlib import Path

from rulebreak.api.models import Error, Example, Golden

CATALOG = (
    Example(
        id="connect-four-endgame",
        name="커넥트 포 · 마지막 네 칸",
        description="상대 차례에 둘 수 있는 수를 찾아 재생하고, 정상 수를 보존한 수정을 검증합니다.",
    ),
    Example(
        id="club-attendance",
        name="동아리 출석",
        description="출석 보너스의 가입 기간과 평생 범위를 비교합니다.",
    ),
    Example(
        id="quest-receipt",
        name="퀘스트 보상",
        description="영수증 재발급이 퀘스트 보상에 미치는 영향을 추적합니다.",
    ),
    Example(
        id="volunteer-points",
        name="봉사 포인트",
        description="봉사 기여도와 보상이 일치하는 정상 규칙을 확인합니다.",
    ),
)


def load_example(ident: str) -> tuple[str, list[Golden]]:
    """Resolve a catalog ID to bundled UTF-8 source and independent protected scenarios."""
    if ident not in {entry.id for entry in CATALOG}:
        raise Error(
            404, "EXAMPLE_NOT_FOUND", "Select a bundled example from the catalog."
        )
    directory = Path(__file__).resolve().parents[3] / "examples" / ident
    if not directory.is_dir():
        directory = (
            Path(sysconfig.get_path("data"))
            / "share"
            / "rulebreak"
            / "examples"
            / ident
        )
    source = (directory / "model.yaml").read_text(encoding="utf-8")
    contract = json.loads((directory / "contract.json").read_text(encoding="utf-8"))
    return source, [Golden.model_validate(item) for item in contract["goldens"]]
