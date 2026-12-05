# 공개 전 보안·라이선스 감사

기준 커밋은 `74fdb46`이다. GitHub에 이미 도달 가능했던 객체와 새로 게시될 객체를 구별했다. 대상은 로컬·원격 추적 브랜치의 도달 가능한 296개 커밋과 고유 파일 객체 5,828개다. 중첩된 gzip 스트림 1,332개(해제 바이트 444,588,170)와 tar 17개 안의 일반 파일 524개도 조사했다. 봉인 데이터는 외부 보관 위치에 유지했다.

## 민감정보

| 확인 항목 | 확인 결과 |
|---|---|
| 자격증명 | 공급자별 키·토큰, 개인키, JWT, 비밀번호 대입, 자격증명을 포함한 URL의 패턴을 검사했다. 실제 자격증명은 발견되지 않았다. 브라우저 실행 로그에서 인증 헤더처럼 잡힌 문자열 한 건은 비밀번호 저장소 옵션과 다음 실행 플래그였다. |
| 환경·서비스 | 추적된 환경 파일은 `.env.example` 하나다. 상대 SQLite 파일을 지정한다. 인증정보나 내부 서비스 주소로 확인된 항목은 없다. |
| 연락처·이미지 | Git 저자 메타데이터, 외부 라이선스의 공개 권리자 연락처, 테스트 자료가 이메일 패턴과 일치했다. 이력의 PNG 62개 고유 객체에서 EXIF·텍스트 청크는 발견되지 않았다. 이미지 픽셀의 OCR은 수행하지 않았다. |
| 로컬 절대경로 | 고유 객체 64개에 작업자의 홈 절대경로가 남아 있고 그중 22개는 이미 원격 브랜치 이력에 있다. 제출 준비 직전 트리에는 과거 재현용 `benchmarks/v2/authoring/repair/results/captures.tar.gz` 안의 `ed42483/raw.json.gz` 오류 필드에서 발견했다. `replicate.py`가 직접 읽는 동결 자료다. |
| 아카이브 소유자 | 기준 트리의 tar 경로 8곳에 작성 환경의 계정 식별명이 파일 소유자 메타데이터로 남았다. 이들은 모두 기존 원격에서 도달 가능했다. |
| 기본 감사기 | `scripts/audit_tree.py --ref 74fdb46 --release`는 추적 항목 4,669개에 대해 지적 0건을 반환했다. 위 압축 멤버 경로는 내용까지 해제한 별도 감사에서 발견했다. |

패턴 검색으로 모든 비밀이나 개인을 식별할 수는 없다. 원격 이력을 교체하지 않았다. 새 오류 로그는 로컬 경로를 치환한 뒤 배포하고, 기존 자료는 원본 해시·재현 경로·기존 심사 결과를 유지한다.

## 브랜치별 게시 판단

최초 원격 6개 브랜치를 기준으로 Git 저자 식별자는 모두 기존 원격 이력에서 확인됐다. 아래 수치는 파일 경로 수가 아닌 새 고유 파일 객체 수다.

| 보고서 | 신규 커밋 / 파일 객체 | 신규 민감정보 확인 |
|---|---:|---|
| 행사 `74fdb46` | 3 / 158 | 신규 자격증명·홈 경로 없음 |
| 자원 `53521b0` | 1 / 88 | 신규 자격증명·홈 경로 없음 |
| 활성 `5bbe8b7` | 1 / 80 | 신규 자격증명·홈 경로 없음 |
| 통합 `7274d76` | 2 / 256 | 신규 자격증명·홈 경로 없음 |
| 계약 확장 `684dfdf` | 1 / 32 | `experiments/EXPAND-05/synthetic-v1/run.tar.gz`의 중첩 실패 캡처에서 개인 홈 경로 발견. 원 브랜치를 로컬 보존하고 원본 신규 게시를 보류한다. |

## 라이선스와 원출처

프로젝트 자체 저작물에 적용되는 라이선스는 MIT다. 잠금파일·배포 원본·개별 고지의 해시를 오프라인 캐시로 다시 비교했다. 의존성 표 272행, Python 릴리스 59개(아카이브 118개·고지 원문 131개), npm 잠금 위치 213개(아카이브 207개·원문 210개·출처 참조 330개), 도구 21개와 커밋 고정 GitHub Actions 3개가 일치했다. npm 참조 중 7개는 패키지 밖의 상류 원문이다. 개발 도구의 별도 라이선스와 빌드에 포함되는 라이브러리·메타스키마의 원 저작권 고지는 해당 목록에서 확인할 수 있다. [프로젝트 라이선스](../../LICENSE) · [권리·재사용 내역](../../REFERENCES.md) · [개별 의존성](../../docs/third-party/dependencies.csv) · [배포 원문](../../LICENSES/)

브라우저 배포에는 Vite가 식별한 9개 패키지와 빌드 헬퍼 2종, JSON Schema 고지를 포함한다. 프로젝트 SVG 2개와 PNG 48개가 추적된다. OS 글꼴, 외부 모델 가중치, 원 게임·행사 규정 PDF는 번들에 포함하지 않는다. 표준 그래프 탐색·SCC, 동적 슬라이싱, 개입/최소성 개념의 참고와 RuleBreak 자체 DSL·전이·검사 로직 및 생성된 OpenAPI 코드를 구별했다. 소스에 표시된 출처와 재사용 문서에 근거한 판단이며 표절 판정이나 독자 저작의 법적 보증은 아니다. [도구·에셋 원장](../third-party/tools.json) · [고지](../../THIRD_PARTY_NOTICES.md)

보드게임 12개는 판본, 발행처, 장면과 생략 범위를 기록했다. 9개 원 링크를 직접 열었다. Love Letter, Monopoly, Yahtzee는 해당 출판사 안내 페이지를 교차 확인했으며 세 PDF의 원 바이트는 이 검사에서 확인하지 못했다. [게임별 근거](../../benchmarks/SOURCES.md) · [Love Letter](https://www.zmangames.com/game/love-letter/) · [Monopoly C1009](https://instructions.hasbro.com/en-us/instruction/monopoly-board-game-for-ages-8-for-2-6-players-includes-8-tokens-tokens-may-vary) · [Yahtzee Deluxe](https://instructions.hasbro.com/en-us/instruction/yahtzee-deluxe-edition)

행사 모델 7개는 MLH의 체크인·팀 구성과 parkrun의 완주·스캔 절차를 참고했다. 68개는 순수 합성이고 결함 50개는 모두 인위적으로 주입했다. 각 단계에서 반영·창작·생략한 조건을 원장과 공식 자료에서 대조했다. 실제 참가자 명단·운영 데이터는 사용하지 않았다. [출처 원장](../optimization/2026-12-05/phase9-event-benchmark/oracle/source-register.json) · [MLH 안내서 8쪽](https://static.mlh.io/docs/guides/high-school-administrator-text.pdf#page=8) · [parkrun 결과](https://support.parkrun.com/hc/en-us/articles/200565343-4-1-Results) · [자원봉사자 역할](https://support.parkrun.com/hc/en-us/articles/20047334957842-3-2-Volunteer-Roles)

제출 증거에서는 공개 직전 중첩 tar까지 검사했다. 이번 E2 tar에서 개인 계정 소유자 필드를 발견해 새 공개 사본의 tar 헤더를 정규화했다. 정규 파일의 내용은 바이트 그대로 보존했고 원 실행의 컨테이너 해시와 공개 컨테이너 해시를 함께 기록했다. Phase 5 비교용 묶음도 중립 헤더로 작성했다. [원장](evidence/security.json) · [의존성 재검산 로그](evidence/license.log) · [캡처별 해시](evidence/benchmarks/benchmark-results.json)
