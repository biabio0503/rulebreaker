# 신규 한국어 문장 독립 실행

2026-12-04 독립 검토자가 처음 작성한 탁상게임 규칙 8개를 실제 FastAPI의 `POST /api/v1/draft`에 전달했다. 번역 제공자는 기본 오프라인 템플릿이다. 두 상태 사이의 수치, 허용·거부 또는 종료 조건을 각 문장과 함께 먼저 고정했다. 작성 당시 개발자가 준비한 24개 자연어 입력, 구현한 패턴 또는 제품의 답은 읽지 않았다. 게임 규칙과 문장은 이 검토자가 합성한 개발 자료다.

| 평가 | 결과 |
|---|---:|
| HTTP 200 | 8/8 |
| 검토 필요 및 미지원 문장을 명시한 응답 | 8/8 |
| 의미를 재생할 수 있는 실행 모델 | 0/8 |
| 잘못된 실행 모델을 제공한 입력 | 0/8 |
| 후보가 있는 입력 중 정상 동작을 모두 충족한 비율 | 분모 0, N/A |

재화의 누적과 임계점에서 종료, 공용 재고 이동, 점수와 승리, 조건을 만족한 통과 후 상태 초기화, 주사위 이동의 초과 처리, 두 플레이어의 교대, 중복 실행할 수 있는 단방향 교환, 차례 안의 두 번째 카드 보너스를 각각 요청했다. 모두 후보가 0개였으므로 독립 기대 수치와 대조할 실행 경로도 없었다. 검토 요청은 평가 분모에 그대로 남는다. 이 8개는 특정 절의 독립 표본이며 모든 한국어 규칙의 성공률을 추정하지 않는다. 이 자료를 본 뒤 추가한 패턴은 같은 입력에서 개발 회귀로 평가한다.

[사전 고정 입력과 기대 실행](independent-prose-inputs.json) SHA-256은 `f8eec9d98979da45fac603d6d3184d92d1f77b162ac2aa428a60e5594634f39e`이다. [전체 실제 응답](independent-prose-responses.json) SHA-256은 `5a3c90f403d200db8162e2653fdac91f5ab6b9d8f802dfaa53f05434514d8a82`이다. 실행 시점 작업 트리에서 주 템플릿과 두 문장 분석 파일의 SHA-256은 각각 `templates.py 3b4b46301494558424985c05f981fab0d5772831caa099fc413690a138b2b26c`, `board_language.py 826a8ab7013b3f3cc93384d5569d3bbdd113b7e8cab0eafa510de28754741022`, `board_fragments.py 5526953523f2df0b440f79508385b1a5ef5a1d5d2896e16522e31666777e7582`였다.

## 재실행

저장소 루트에서 실행한다. TestClient가 실제 ASGI 라우터에 HTTP 요청을 보내며 제품 데이터베이스와 원격 모델은 사용하지 않는다.

```sh
PYTHONPATH=backend .venv/bin/python -B - <<'PY'
import hashlib
import json
from pathlib import Path
from fastapi import FastAPI
from fastapi.testclient import TestClient
from rulebreak.api.drafts import router

app = FastAPI()
app.include_router(router)
cases = json.loads(Path("benchmarks/reports/independent-prose-inputs.json").read_text())
with TestClient(app) as client:
    results = {}
    for case in cases:
        r = client.post("/api/v1/draft", json={"text": case["text"], "provider": "template"})
        r.raise_for_status()
        results[case["id"]] = r.json()
        print(case["id"], len(r.json()["candidates"]))
encoded = (json.dumps(results, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
print(hashlib.sha256(encoded).hexdigest())
PY
```
