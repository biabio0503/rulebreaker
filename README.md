# RuleBreak
> 동일한 기여에도 더 많은 보상을 받는 가상 행동 조합을 탐색하고, 정상 보상을 보존하는 규칙 수정안을 검증하는 오픈소스 지향 IDE.

**현재 상태: 기획 및 개발 관리 단계.** 최초 저장소에는 제목만 있었으며 이 문서 세트는 구현 전 기준이다. 실행 가능한 제품, 실제 스크린샷, 공개 배포 URL, 테스트 통과 결과는 아직 없다. 아래 예시/설치 구조는 계획이다.

## 왜 RuleBreak인가
동아리 포인트, 게임 퀘스트, 봉사 보상 등의 규칙은 각각 타당해 보여도 상호작용 때문에 재가입·반복 행동 등이 부당 보상을 만들 수 있다. 단순 규칙 lint나 일반 채팅 답변 대신 명시적인 기여 기준, 탐색 범위, 재현 가능한 정상/악용 trace, 정상 손실 및 fresh search 증거를 제공하는 것이 목표다. Alloy/TLC의 반례 탐색, OPA의 정책 테스트, Z3의 최적화와 인접하지만 도메인별 통합 workflow로 차별화하고자 한다. 유일성은 주장하지 않으며 실제 실행 비교가 필요하다.

## 계획된 핵심 기능
- Rule Studio: YAML/폼 편집, 선택적 자연어 초안 및 모호한 해석 비교.
- Simulator + Exploit Hunter: deterministic state transition, bounded search, 동일 기여 대비 reward gap.
- Exploit Replay + Rule Graph: 정상/악용 trace, 규칙별 기여, 최소 재현 및 관계 그래프.
- Patch Lab + Verification: 후보 diff, Pareto/정상 손실, 기존 exploit + fresh bounded hunt + golden regression.
- Version History + Dashboard + Report: immutable revision, 적용/복원, 실제 증거 export.

## 설계 예시 (실행 결과가 아닌 수기 oracle)
동아리 출석 10점, 최초 출석 20점 보너스. membership마다 최초 상태를 초기화하면 정상 3회 출석 50점 vs 탈퇴·재가입 후 3회 출석 90점(동일 기여 3회, gap 40). 보너스를 lifetime 최초로 제한하면 예시에서 50/50. 실제 패치는 정상 재가입 의도/정책에 따라 달라지며 사용자 검토 필요. 전체 안전 보증이 아니라 지정한 범위 내 검증이다. YAML 초안과 정확한 알고리즘은 [SPEC.md](SPEC.md).
## 기술 / 아키텍처 (예정)
```
React/TypeScript IDE → FastAPI DTO → deterministic core
                                     DSL → transition → pair search
                                          → replay → patch → verify
                         SQLite ← revisions/runs/reports; bounded worker
```
Python 3.11, FastAPI, Pydantic, PyYAML/Lark, SQLite, React/TS/Vite, Monaco, React Flow, pytest/Hypothesis/Playwright. 선택적 Z3 및 Ollama; 모델 학습/영상/센서/외부 데이터 불필요. 실제 설치 버전은 lock 및 inventory 작성 후 공개.
## 설치 / 실행 / 테스트
현재 소스/pyproject/package.json이 없으므로 실행 불가. 개발 후 예정 절차(검증 전): Python venv → pip install -e ".[dev]" → uvicorn local API; frontend npm ci → npm run dev; pytest, npm run lint/typecheck/build, Playwright. 실제 명령, 지원 환경과 포트는 [PLAN](PLAN.md) T-01/T-15에서 확정하고 clean checkout으로 확인한 후 여기 업데이트. 기본 로컬 모드에서는 API key 불필요를 목표로 하며 optional Ollama는 별도 설정 문서화. 환경 변수: 예정 RULEBREAK_DB_PATH, RULEBREAK_HOST(기본 loopback), optional OLLAMA_BASE_URL; 아직 구현되지 않음. .env.example 작성 예정, secret commit 금지.
## 저장소 구조
현재 확인된 제품 파일은 없음(기존 README 제목만); 관리 파일 7종이 root에 있으며 제품 소스는 아직 없다. 예정 구조: backend/rulebreak/ (core/API/storage/worker), frontend/ (IDE), tests/, examples/, docs/evidence/, pyproject.toml, locks. 
## 개발/기여
[AGENTS](AGENTS.md) 행동 규칙 · [SPEC](SPEC.md) 요구사항 · [PLAN](PLAN.md) 개발 작업 · [RUBRIC](RUBRIC.md) 평가 · [PROGRESS](PROGRESS.md) 실제 상태 · [EVALUATION](EVALUATION.md) 증거. 작은 branch/commit, requirement/task ID, 테스트와 출처 포함; 대규모 변경 전 scope 확인. 
## 한계 / 향후
유한 bounds, 명시적 기여 기준, 모델 정확성에 의존; 미발견은 안전 증명 아님. 실제 서비스 공격, unrestricted code, 무제한 탐색 제외. 선택 확장: Z3 교차검증, CLI/CI, DSL 범위 확대.
## 라이선스 / 출처
프로젝트 LICENSE 미확정(MIT 후보); 공개 저장소라는 사실만으로 재사용 권한이 부여되지는 않는다. 실제 외부 오픈소스 코드/asset/model 사용 내역 없음(초기 상태 기준). 채택 후보: https://github.com/fastapi/fastapi , https://github.com/pydantic/pydantic , https://github.com/yaml/pyyaml , https://github.com/lark-parser/lark , https://github.com/facebook/react , https://github.com/microsoft/monaco-editor , https://github.com/xyflow/xyflow , https://github.com/Z3Prover/z3 , https://github.com/ollama/ollama . 실제 사용 여부/버전/라이선스/변경·출처를 lock + NOTICE/REFERENCES에 기록하고 호환성 확인 후 release. 후보 링크는 사용 사실을 의미하지 않는다.
- Alloy Analyzer: https://alloytools.org/spec.html — 유한 scope의 반례 탐색. https://alloytools.org/faq/how_does_the_alloy_analyzer_differ_from_theorem_provers.html
- TLA+ TLC: https://lamport.azurewebsites.net/tla/tools.html — 명시 상태 모델 검사 및 safety/liveness.
- OPA: https://www.openpolicyagent.org/docs/policy-testing — Rego 정책과 테스트.
- Z3: https://microsoft.github.io/z3guide/docs/optimization/combiningobjectives/ — 다목적/Pareto 최적화.
- 위 공식 자료는 2026-12-04 확인. 문서 비교만 수행했고 실제 경쟁 제품 실행 비교는 아직 수행하지 않음. 관련 연구/유사 구현 추가 조사 필요; 세계 최초 주장 금지.
과제 제출: 공개 repo URL + 제출 시점의 source ZIP, README 필수(2026-12-06 23:59 KST). 제출용 산출물은 실제 제품 검증 이후 생성.
