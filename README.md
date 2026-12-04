# RuleBreak

동아리 출석, 퀘스트, 봉사 포인트처럼 사용자가 정의한 가상 보상 제도를 로컬에서 검토하는 프로젝트다. 동일한 기여를 한 행동 경로 사이의 보상 차이를 찾고, 정상 행동을 보존하는 규칙 수정을 검증하는 것이 목표다.

## 개발 사본 실행

현재 확인한 환경은 macOS arm64, Python 3.11.18, Node 24다. 저장소 루트에서 다음 명령으로 Python 의존성을 설치하고 예제 모델의 구조 계약을 검사한다. uv와 Node/npm이 필요하다.

```sh
uv sync --locked --extra dev --python 3.11
uv run --no-sync pytest -q tests/test_schema.py
cd frontend
npm ci
```

세 사례의 모델은 `examples/<사례>/model.yaml`에 있다. 같은 디렉터리의 `contract.json`은 설계자가 고정한 기대 행동과 보상을 담는다. 동아리 예제에서는 출석 3회에 50점을 기대한다. 재가입으로 보너스를 두 번 더 받으면 같은 출석 3회에 90점이 된다. 실제 엔진 및 브라우저 검증은 개발 기록에서 확인할 수 있다.

[요구사항](SPEC.md) · [작업 계획](PLAN.md) · [품질 기준](RUBRIC.md) · [개발 현황](PROGRESS.md) · [검증 기록](EVALUATION.md) · [기여 지침](AGENTS.md)

## 라이선스

소유자가 프로젝트 라이선스 결정을 보류했다. 공개 배포와 제출용 ZIP 검증은 대기 중이다.
