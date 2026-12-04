# RuleBreak 실행 보고서

## verify · COMPLETE

- 실행 ID · e1461747658e4776a51151c9c5b7fb2b
- 프로젝트 ID · 37eda4ac9a5b498eb710bb9103501640
- 규칙 버전 ID · 07e1e37827764a4599d0147ce15bcb62
- 규칙 SHA-256 · b46528aa4e8c81f83da585719b3d8c0f2166f069a22e480e85b0aa153d686b04
- 결과 SHA-256 · 8d0a14ce6a1e1c7616bfbc52cec47085cae8335037cca50f3a56f65401c5d1d6
- 엔진 · 0.1.1 · seed 0
- 실행 시간 · 7 ms
- 시작 · 2026-12-04T03:50:29.342509+00:00
- 종료 · 2026-12-04T03:50:29.349675+00:00
- 탐색 설정 · depth=8, max_states=50000, timeout_s=10

## 실행 결과

- 방문 상태 · 31
- 비교 가능한 기여 조합 · 6
- 발견된 보상 차이 쌍 · 0
- 범위 내 최대 격차 · 0
- 불변식 위반 · 0
- 검증 판정 · PASS
- 탐색 상태 · COMPLETE
- 보존된 시나리오 · 5
- 전체 시나리오 · 5
- 재생한 기존 반례 · 4
- 후보 SHA-256 · 4c84113c511d3ab988bbf31699c64df4ebf0a7a714212c4ca29278f41d12f8fb
- 판정 근거 · COMPLETE_WITHIN_BOUNDS

## 연결된 hunt 실행

- 실행 ID · b8ba4fcf22894e29b8cdd3cc376d0c07
- 결과 SHA-256 · b7ff7091329adebaef53f392ee89c6362ce1e185ee28597a65383dbdb8f2699b
- 상태 · COMPLETE

- 방문 상태 · 42
- 비교 가능한 기여 조합 · 6
- 발견된 보상 차이 쌍 · 4
- 범위 내 최대 격차 · 40
- 불변식 위반 · 0
- 탐색 상태 · COMPLETE

**member · +40**

- 정상 50점 · member.join() → member.attend() → member.attend() → member.attend()
- 대안 90점 · member.join() → member.attend() → member.leave() → member.join() → member.attend() → member.leave() → member.join() → member.attend()
- 기여 · attended=3

**member · +20**

- 정상 40점 · member.join() → member.attend() → member.attend()
- 대안 60점 · member.join() → member.attend() → member.leave() → member.join() → member.attend()
- 기여 · attended=2

**member · +20**

- 정상 60점 · member.join() → member.attend() → member.attend() → member.attend() → member.attend()
- 대안 80점 · member.join() → member.attend() → member.attend() → member.attend() → member.leave() → member.join() → member.attend()
- 기여 · attended=4

**member · +20**

- 정상 70점 · member.join() → member.attend() → member.attend() → member.attend() → member.attend() → member.attend()
- 대안 90점 · member.join() → member.attend() → member.attend() → member.attend() → member.attend() → member.leave() → member.join() → member.attend()
- 기여 · attended=5

## 연결된 patch 실행

- 실행 ID · e69641eb4df845e49ce43c7412510c67
- 결과 SHA-256 · a303b32e5e397c36a700cef57526ac7d431b049d7c3f0b1842599c614fc98c27
- 상태 · COMPLETE

- 탐색 상태 · COMPLETE
- 편집 예산 · 4
- 후보 수 한도 · 200
- 후보 4c84113c511d3ab988bbf31699c64df4ebf0a7a714212c4ca29278f41d12f8fb · 편집 비용 1 · 잔여 격차 0 · 정상 실패 0 · 보상 손실 0 · Pareto True
- 후보 d87000b8147d5aff889d026898e8cfeb9d59040d32ff5aa3d2f39acb3ccf87f1 · 편집 비용 1 · 잔여 격차 0 · 정상 실패 4 · 보상 손실 80 · Pareto False
- 후보 089b86189839eba733883af19cddf388d896c450a95d8404cbf96f2d9e3f2ca6 · 편집 비용 1 · 잔여 격차 20 · 정상 실패 4 · 보상 손실 40 · Pareto False

## 해석 범위

- 판정 범위는 저장된 규칙, 기여 원장, 정상 정책, 명시한 탐색 설정에 한정됩니다.
- 비교 기준이 없는 경로나 일부만 탐색한 결과에서는 전체 최대 격차를 확정할 수 없습니다.
