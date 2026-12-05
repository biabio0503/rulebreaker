# 품질 검증 재현

`8a8e5d3626a7b24acadc58700a70723f59b58a45`은 엔진·UI·테스트 동결판이다. `4dd5ba2b830bafd845a8d8c4d591f9ea8a77836a`의 변경 파일은 REFERENCES.md 하나다. 두 SHA를 각각 새 로컬 클론으로 체크아웃한다. 별도 클론이므로 editable 설치와 브라우저 백엔드가 그 클론의 코드를 사용한다.

먼저 절대경로 환경 변수 `RULEBREAK_UV`(uv 0.13.12), `RULEBREAK_PYTHON`(Python 3.11.18), `UV_CACHE_DIR`(uv 잠금 캐시), `npm_config_cache`(npm 캐시), `NPM_NOTICE_CACHE`(원본 npm 배포본·별도 상류 고지 7건), `QUALITY_SCRIPTS`(이 디렉터리)를 지정한다. Node 24와 Playwright Chromium revision 1248이 설치된 macOS에서 실행했다. 스크립트는 처음 실행하는 출력 경로와 실제 체크아웃의 전체 커밋 해시를 요구한다. 네트워크 차단 브라우저 시험은 macOS sandbox-exec 정책 및 loopback 포트 4173·8011을 사용한다. API 설치 시험도 loopback 바인딩이 필요하다.

```sh
export CANDIDATE="$(git rev-parse HEAD)" OUT=/absolute/path/to/new/evidence
mkdir -p "$OUT" .uv-cache
ln -s "$UV_CACHE_DIR/license-sources" .uv-cache/license-sources
"$RULEBREAK_UV" sync --locked --extra dev --offline --python "$RULEBREAK_PYTHON"
npm ci --offline --no-audit --no-fund --prefix frontend
npm ci --offline --no-audit --no-fund --prefix frontend/scripts/contracts
```

코드 동결판에서 다음 네 명령을 실행한다.

```sh
bash "$QUALITY_SCRIPTS/run_quality.sh" static
bash "$QUALITY_SCRIPTS/run_quality.sh" python
bash "$QUALITY_SCRIPTS/run_quality.sh" browser
bash "$QUALITY_SCRIPTS/run_quality.sh" install
```

배포 후보를 별도로 체크아웃하고 동일한 준비 절차에서 새 `OUT`을 설정한다. 패키지와 설치를 재검사한다.

```sh
bash "$QUALITY_SCRIPTS/run_packaging.sh"
bash "$QUALITY_SCRIPTS/run_quality.sh" install
```

각 명령의 종료 코드는 *-status.tsv에 있다. stdout·stderr를 함께 보존했고, 공개 로그에는 호스트의 절대 경로·터미널 제어 문자와 줄 끝 여백을 정리했다. log-digests.json은 원본 바이트와 공개 로그의 지문을 함께 기록한다.
