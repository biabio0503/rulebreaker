# 의존성과 라이선스

추가한 npm·Python 패키지는 0개다. `frontend/package.json`, 두 npm 잠금 파일, `pyproject.toml`, `uv.lock`과 생성 OpenAPI 계약은 Phase 11 기준과 일치한다. 시스템 글꼴과 프로젝트 브랜드 SVG·직접 작성한 아이콘을 사용한다. 모델, 코드, 글꼴 또는 이미지 CDN 요청을 추가하지 않았다.

| 재사용한 항목 | 사용 위치 / 배포 조건 확인 |
|---|---|
| React 19.3.1·React DOM 19.3.1 (MIT) | 컨텍스트와 portal로 한 세션의 패널에 편집기·분석·재생을 연결 |
| yaml 2.9.0 (ISC), react-simple-code-editor 0.14.1 (MIT) | 예제 입력의 직렬화, 원문 보존, 구문 강조·줄 번호·검색 |
| AJV 8.20.0 (MIT) | 기존 생성 스키마로 실제 서버 응답 확인 |
| 공개 행사 모델·의도 문서 | 같은 저장소의 Phase 9 inputs/models와 inputs/contracts에서 p25092fcbf8, p6f38a4f2e4 각 한 쌍. 제품이 포함하는 데이터는 두 공개 모델과 그 저작 의도다. 표본의 평가 결과나 오라클을 불러올 필요가 없다. |
| IDE·DevTools 패널 구성 | Phase 11의 작업 구조와 조작 원칙을 참고한 RuleBreak 구현. 외부 서비스 화면, 상표 에셋, 제품 코드 복사 없음. |

기존 라이선스 원장 272개를 대조했고 빌드 고지를 배포 산출물에서 검사했다. Vite의 기본 청크 크기 안내는 기준 빌드와 이번 빌드에 모두 있었다. JS gzip은 212.61→226.45 kB, CSS gzip은 6.06→9.64 kB다. [원장 확인](logs/licenses.txt) · [빌드 고지 확인](logs/distribution-licenses.txt) · [변경 전](logs/baseline-build.txt) · [변경 후](logs/final-build.txt) · [기존 출처 원장](../../../REFERENCES.md)
