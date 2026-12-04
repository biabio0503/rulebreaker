# 외부 라이선스 원문

RuleBreak 자체 라이선스는 저장소 루트의 [LICENSE](../LICENSE)다. 이 디렉터리에는 상류 배포본에서 확인한 저작권 문구, 라이선스, NOTICE 및 별도 약관을 보존한다.

| 찾는 대상 | 찾아보는 방법 |
| --- | --- |
| Python 패키지 | [python.json](../docs/third-party/python.json)에서 `이름@버전`을 찾는다. `texts`는 원문 파일, `text_sha256`은 원문 바이트의 지문이다. 기준 wheel과 sdist의 표기가 다르면 검토 메모를 함께 읽는다. |
| JavaScript 패키지 | [npm.json](../docs/third-party/npm.json)에서 패키지 키를 찾는다. 서로 다른 배포본에 같은 원문이 있으면 같은 파일을 참조한다. `text_sources`로 실제 tarball의 경로와 파일 헤더의 바이트 범위까지 추적할 수 있다. |
| 설치·빌드·검증 도구, 모델, JSON Schema | [tools.json](../docs/third-party/tools.json)에서 `license_files`와 공식 출처를 확인한다. 별도의 배포 허락이 확인되지 않은 Chrome 전용 약관은 공식 배포 위치와 해시로 연결한다. |
| 사용 범위와 출처 유형 | [전체 목록](../docs/third-party/dependencies.csv), [출처 분류](../REFERENCES.md)와 [배포 조건](../THIRD_PARTY_NOTICES.md)을 확인한다. |

상류 파일은 인코딩, 줄바꿈, 역사적 저작권 문구와 오탈자를 포함해 원래 바이트를 유지한다. 사용 범위와 보완 설명은 출처 기록에 작성한다.
