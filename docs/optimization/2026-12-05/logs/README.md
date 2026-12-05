# 실행 로그

`public-benchmark.log`에는 실제 수집·채점 명령, 분할별 출력, 전체 벽시계·CPU 시간이 있다. `regression.log`와 `frontend-playwright.log`는 최종 전체 회귀다. 이름에 `first`가 붙은 파일은 수정 또는 재실행 전의 기록이다. 표준 출력이나 오류 출력을 쓰지 않는 검사는 빈 로그와 해당 결과 JSON을 남긴다.

배포용 텍스트 로그의 개인 홈·작업 경로·호스트 임시 폴더 접두사만 정규화했다. 변경된 로그의 원본 바이트는 이 작업 트리의 `logs/raw-local/`에 보존했다. 원본 및 커밋된 로그의 SHA-256을 [로그 해시 대장](log-hashes.json)에 기록했다. 예측·채점·실행시간의 원시 데이터는 [capture](../capture/)에 그대로 있다.
