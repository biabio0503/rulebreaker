# 제출 준비 저장소 감사

**후속 작업 브랜치는 `feature/submission-polish`다.** 시작점은 행사 보고 `74fdb46`이며 제품 코드는 `4dd5ba2`와 동일하다. 기준선 `ceb8405`와 보고 `958d1fe`, Phase 8 평가 `fb922c7`도 GitHub에 보존되어 있다. 기존 default `main`은 `59a3ee9`다. [커밋 관계](COMMIT_LINEAGE.md) · [분기 당시 전체 Git 현황](BRANCH_INVENTORY.md)

## 동기화와 작업 트리

- 시작 시 원격은 6개 브랜치였다. 최초 A/B와 Phase 8의 최신 Actions는 각각 성공이었다. 기존 제출 2개 및 원격 codex/dev HEAD도 성공이었고 main의 해당 HEAD에 대한 실행은 조회 결과에 없었다. 이전 codex/dev의 실패 기록도 원격에 남아 있다. [기준선 CI](https://github.com/biabio0503/rulebreaker/actions/runs/47470159294) · [Phase 8 CI](https://github.com/biabio0503/rulebreaker/actions/runs/47490283125)
- 누락됐던 행사 평가 `74fdb46`, Phase 4 자원 `53521b0`, Phase 6 도달·활성 `5bbe8b7`, 독립 통합 보고 `7274d76`을 별도 브랜치로 게시했다. Phase 8의 기각 대조 `30a8cbe`와 초기 대칭성 대조 `3b9230a`도 원래 브랜치에 보존했다. 새 객체의 자격증명·개인경로와 저자 메타데이터를 조사한 뒤 일반 push를 사용했다. 채택 제품은 이 실험 브랜치들을 새로 병합하지 않았다.
- Phase 5 제품 `7abfbef`는 원격 후보의 조상이다. 독립 전체 보고 `684dfdf`의 원본은 중첩 실패 로그의 개인 경로 때문에 로컬 브랜치에 보존했다. 공개 E2 재현에서는 원본 채점기가 읽는 9개 파일을 제공한다. [보안·출처 감사](SECURITY_AND_LICENSE_AUDIT.md) · [실행 절차](reproduction/README.md)
- 기존 로컬 브랜치 33개·작업 트리 29개 중 임시 개발 트리 4개에 미커밋 자료가 있었다. 변경 9개·미추적 24개가 있는 4개 트리의 상태는 [전체 목록](BRANCH_INVENTORY.md)에 파일 단위로 기록했다. 분기 후 기존 트리를 수정·삭제하지 않았다. 로컬 실험이나 검토 전 변경 전체를 원격으로 보내지 않았다.
- 제출 ZIP과 기본 브랜치 통합은 UI 개선 및 최종 배포 검토 후 결정한다. 기존 원격 이력에 남은 개인 경로·tar 소유자 정보는 최종 배포 범위 결정 항목이다.

## 감사 자료

[파일별 수량·용량](FILE_INVENTORY.md) · [정리 결정](CLEANUP_REPORT.md) · [제품 방향](PRODUCT_DIRECTION.md) · [지원 기능](PRODUCT_SCOPE.md) · [독자별 문서](DOCUMENTATION_POLICY.md) · [실행 결과](REGRESSION_REPORT.md) · [UI 인계](UIUX_HANDOFF.md) · [기계 판독 지표](metrics.json)

## 게시한 판본의 GitHub Actions

행사·자원·도달·통합 보고서 4개 브랜치의 품질 워크플로가 성공했다. 대조용 두 시안은 Python 검사 단계에서 실패했다. 기각·비채택 판본의 당시 코드를 보존했다. 제출 브랜치의 실행은 새 커밋별로 확인할 수 있다. [6개 판본별 SHA·실행 URL·결과](evidence/ci-at-preservation.json) · [제출 브랜치 Actions](https://github.com/biabio0503/rulebreaker/actions?query=branch%3Afeature%2Fsubmission-polish)
