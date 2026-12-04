# 규칙 분석 보고서

## 분석 범위

- 규칙 · ` position ` · 실행 해시 ` 10d28e32afdcd02fee3cdee164c0e02acbffd6a05413ffed6974207a6161524b `
- 저장 판본 · ` 확인 불가 `
- 기준 실행 해시 · ` a6c20e2c1f450801900b80d15597739976ba1eefe7842e1364018a600a650076 `
- 분석 모드 · ` reference `
- 판정 · ` CONFIRMED `
- 탐색 종료 · ` partial ` · ` depth_limit `
- 예산 · 깊이 24수, 상태 12000개, 전이 1000000회, 3초
- 실제 탐색 · 상태 513개, 행동 검사 6474회

## 검증 조건

- 입력 계약 · ` {"mode":"reference","bounds":{"depth":24,"states":12000,"transitions":1000000,"seconds":3},"state_observation_mode":"focused","properties":[],"reference_policy":{"required":["permission","terminal","reward"],"allowed":[]}} `
- 조건별 검사 횟수 · ` {"states":1052,"permissions":6474} `

## 발견 결과

### 1. ` permission `

- 유형 · ` permission ` · 확실성 ` CONFIRMED `
- 영향도와 근거 · ` medium ` · ` observable_rule_violation `
- 출처 · ` reference ` · ` required edition observable `
- 조건 · ` permission `
- 관측 주체 · ` table ` · 기대 ` false ` · 실제 ` true `
- 이 반례의 발생 조건 · ` 2수 시도에 table 관점에서 permission의 기준 판본 값은 false, 분석 판본 값은 true입니다. ` ` 종점 행동 table / sell_indiana 시도가 허용되었습니다 (ALLOWED). state.bank_houses 2 → 3, state.cash 450 → 525, state.indiana 3 → 2. `
- 추가 관측 · ` {"edition_requirement":true,"candidate_reason":"ALLOWED","reference_reason":"GUARD_FALSE"} `
- 종점 차이를 해소한 규칙 · 묶음 1 · ` candidate · actions.5.guard · 117행 10열 ` · 이 규칙을 기준 판본 값으로 함께 바꾸고 같은 행동열을 재생해 종점 일치 확인
- 관련 위치 · ` candidate · actions.5.guard · 117행 10열 `, ` reference · actions.5.guard · 117행 10열 `
- 증거 해시 · ` 18d7c2ff0a0dab3addd43db1bd3885383dd1145821cdc3d5fdf75cba63a478e7 `
- 관련 규칙·변수 · ` action:sell_indiana `, ` state:hotel_indiana `, ` state:indiana `

#### 분석 규칙의 반례 기록

- 초기 상태 · ` {"table":{"state":{"bank_hotels":12,"bank_houses":3,"cash":600,"closed":false,"hotel_illinois":false,"hotel_indiana":false,"hotel_kentucky":false,"illinois":3,"indiana":3,"kentucky":3,"other_houses":20},"reward":0,"contribution":{"rounds":0},"terminal":false}} `

1. ` table / build_illinois `
   - 대상 · ` 확인 불가 ` · 행동 결과 ` ALLOWED ` · 허용 ` true `
   - 선언된 허용 조건 · ` 행동 build_illinois의 허용 조건은 "not hotel_illinois and illinois < 4 and cash >= 150 and bank_houses > 0 and (illinois <= kentucky or hotel_kentucky) and (illinois <= indiana or hotel_indiana)"입니다. 이 단계의 평가 결과는 true입니다. `
   - guard · ` true ` · 효과별 평가·실행 ` [{"rule_id":"build_illinois.effects.0","condition":true,"fired":true,"reward_delta":0,"contribution_delta":{},"assignment":["illinois",4]},{"rule_id":"build_illinois.effects.1","condition":true,"fired":true,"reward_delta":0,"contribution_delta":{},"assignment":["cash",450]},{"rule_id":"build_illinois.effects.2","condition":true,"fired":true,"reward_delta":0,"contribution_delta":{},"assignment":["bank_houses",2]}] `
   - 이전 상태 · ` {"table":{"state":{"bank_hotels":12,"bank_houses":3,"cash":600,"closed":false,"hotel_illinois":false,"hotel_indiana":false,"hotel_kentucky":false,"illinois":3,"indiana":3,"kentucky":3,"other_houses":20},"reward":0,"contribution":{"rounds":0},"terminal":false}} `
   - 이후 상태 · ` {"table":{"state":{"bank_hotels":12,"bank_houses":2,"cash":450,"closed":false,"hotel_illinois":false,"hotel_indiana":false,"hotel_kentucky":false,"illinois":4,"indiana":3,"kentucky":3,"other_houses":20},"reward":0,"contribution":{"rounds":0},"terminal":false}} `
   - 변화 · ` table / state.bank_houses 3 → 2 `, ` table / state.cash 600 → 450 `, ` table / state.illinois 3 → 4 `
   - 수별 위치 · ` candidate · actions.8.id · 151행 7열 `, ` candidate · actions.8.guard · 152행 10열 `, ` candidate · actions.8.effects.0 · 154행 5열 `, ` candidate · actions.8.effects.1 · 156행 5열 `, ` candidate · actions.8.effects.2 · 158행 5열 `

2. ` table / sell_indiana ` · 최초 위반 · 반례 종점
   - 대상 · ` 확인 불가 ` · 행동 결과 ` ALLOWED ` · 허용 ` true `
   - 선언된 허용 조건 · ` 행동 sell_indiana의 허용 조건은 "not hotel_indiana and indiana > 0"입니다. 이 단계의 평가 결과는 true입니다. `
   - guard · ` true ` · 효과별 평가·실행 ` [{"rule_id":"sell_indiana.effects.0","condition":true,"fired":true,"reward_delta":0,"contribution_delta":{},"assignment":["indiana",2]},{"rule_id":"sell_indiana.effects.1","condition":true,"fired":true,"reward_delta":0,"contribution_delta":{},"assignment":["cash",525]},{"rule_id":"sell_indiana.effects.2","condition":true,"fired":true,"reward_delta":0,"contribution_delta":{},"assignment":["bank_houses",3]}] `
   - 이전 상태 · ` {"table":{"state":{"bank_hotels":12,"bank_houses":2,"cash":450,"closed":false,"hotel_illinois":false,"hotel_indiana":false,"hotel_kentucky":false,"illinois":4,"indiana":3,"kentucky":3,"other_houses":20},"reward":0,"contribution":{"rounds":0},"terminal":false}} `
   - 이후 상태 · ` {"table":{"state":{"bank_hotels":12,"bank_houses":3,"cash":525,"closed":false,"hotel_illinois":false,"hotel_indiana":false,"hotel_kentucky":false,"illinois":4,"indiana":2,"kentucky":3,"other_houses":20},"reward":0,"contribution":{"rounds":0},"terminal":false}} `
   - 변화 · ` table / state.bank_houses 2 → 3 `, ` table / state.cash 450 → 525 `, ` table / state.indiana 3 → 2 `
   - 수별 위치 · ` candidate · actions.5.id · 116행 7열 `, ` candidate · actions.5.guard · 117행 10열 `, ` candidate · actions.5.effects.0 · 119행 5열 `, ` candidate · actions.5.effects.1 · 121행 5열 `, ` candidate · actions.5.effects.2 · 123행 5열 `

#### 기준 규칙의 반례 기록

- 초기 상태 · ` {"table":{"state":{"bank_hotels":12,"bank_houses":3,"cash":600,"closed":false,"hotel_illinois":false,"hotel_indiana":false,"hotel_kentucky":false,"illinois":3,"indiana":3,"kentucky":3,"other_houses":20},"reward":0,"contribution":{"rounds":0},"terminal":false}} `

1. ` table / build_illinois `
   - 대상 · ` 확인 불가 ` · 행동 결과 ` ALLOWED ` · 허용 ` true `
   - guard · ` true ` · 효과별 평가·실행 ` [{"rule_id":"build_illinois.effects.0","condition":true,"fired":true,"reward_delta":0,"contribution_delta":{},"assignment":["illinois",4]},{"rule_id":"build_illinois.effects.1","condition":true,"fired":true,"reward_delta":0,"contribution_delta":{},"assignment":["cash",450]},{"rule_id":"build_illinois.effects.2","condition":true,"fired":true,"reward_delta":0,"contribution_delta":{},"assignment":["bank_houses",2]}] `
   - 이전 상태 · ` {"table":{"state":{"bank_hotels":12,"bank_houses":3,"cash":600,"closed":false,"hotel_illinois":false,"hotel_indiana":false,"hotel_kentucky":false,"illinois":3,"indiana":3,"kentucky":3,"other_houses":20},"reward":0,"contribution":{"rounds":0},"terminal":false}} `
   - 이후 상태 · ` {"table":{"state":{"bank_hotels":12,"bank_houses":2,"cash":450,"closed":false,"hotel_illinois":false,"hotel_indiana":false,"hotel_kentucky":false,"illinois":4,"indiana":3,"kentucky":3,"other_houses":20},"reward":0,"contribution":{"rounds":0},"terminal":false}} `
   - 변화 · ` table / state.bank_houses 3 → 2 `, ` table / state.cash 600 → 450 `, ` table / state.illinois 3 → 4 `
   - 수별 위치 · ` reference · actions.8.id · 151행 7열 `, ` reference · actions.8.guard · 152행 10열 `, ` reference · actions.8.effects.0 · 154행 5열 `, ` reference · actions.8.effects.1 · 156행 5열 `, ` reference · actions.8.effects.2 · 158행 5열 `

2. ` table / sell_indiana ` · 최초 위반 · 반례 종점
   - 대상 · ` 확인 불가 ` · 행동 결과 ` GUARD_FALSE ` · 허용 ` false `
   - guard · ` false ` · 효과별 평가·실행 ` [] `
   - 이전 상태 · ` {"table":{"state":{"bank_hotels":12,"bank_houses":2,"cash":450,"closed":false,"hotel_illinois":false,"hotel_indiana":false,"hotel_kentucky":false,"illinois":4,"indiana":3,"kentucky":3,"other_houses":20},"reward":0,"contribution":{"rounds":0},"terminal":false}} `
   - 이후 상태 · ` {"table":{"state":{"bank_hotels":12,"bank_houses":2,"cash":450,"closed":false,"hotel_illinois":false,"hotel_indiana":false,"hotel_kentucky":false,"illinois":4,"indiana":3,"kentucky":3,"other_houses":20},"reward":0,"contribution":{"rounds":0},"terminal":false}} `
   - 변화 · 변화 없음
   - 수별 위치 · ` reference · actions.5.id · 116행 7열 `, ` reference · actions.5.guard · 117행 10열 `

## 추가로 관찰된 상태 차이

### ` table / indiana ` · 2수

- 관찰 근거 · 행동 허용 여부
- 분석 규칙 · ` table / indiana ` · 허용 · ` 3 ` → ` 2 `
- 정상 기준 · ` table / indiana ` · 거부 · ` 3 ` → ` 3 `
- 두 판본에서 같았던 행동 전 조건 · ` {"illinois":4} `
1. 분석 규칙 ` table / build_illinois ` · 정상 기준 ` table / build_illinois `
2. 분석 규칙 ` table / sell_indiana ` · 정상 기준 ` table / sell_indiana ` · 상태 관찰
### ` table / indiana ` · 2수

- 관찰 근거 · 행동 허용 여부
- 분석 규칙 · ` table / indiana ` · 허용 · ` 3 ` → ` 2 `
- 정상 기준 · ` table / indiana ` · 거부 · ` 3 ` → ` 3 `
- 두 판본에서 같았던 행동 전 조건 · ` {"kentucky":4} `
1. 분석 규칙 ` table / build_kentucky ` · 정상 기준 ` table / build_kentucky `
2. 분석 규칙 ` table / sell_indiana ` · 정상 기준 ` table / sell_indiana ` · 상태 관찰
### ` table / bank_houses ` · 2수

- 관찰 근거 · 행동 허용 여부
- 분석 규칙 · ` table / bank_houses ` · 허용 · ` 2 ` → ` 3 `
- 정상 기준 · ` table / bank_houses ` · 거부 · ` 2 ` → ` 2 `
- 두 판본에서 같았던 행동 전 조건 · ` {"illinois":4} `
1. 분석 규칙 ` table / build_illinois ` · 정상 기준 ` table / build_illinois `
2. 분석 규칙 ` table / sell_indiana ` · 정상 기준 ` table / sell_indiana ` · 상태 관찰
### ` table / cash ` · 2수

- 관찰 근거 · 행동 허용 여부
- 분석 규칙 · ` table / cash ` · 허용 · ` 450 ` → ` 525 `
- 정상 기준 · ` table / cash ` · 거부 · ` 450 ` → ` 450 `
- 두 판본에서 같았던 행동 전 조건 · ` {"illinois":4} `
1. 분석 규칙 ` table / build_illinois ` · 정상 기준 ` table / build_illinois `
2. 분석 규칙 ` table / sell_indiana ` · 정상 기준 ` table / sell_indiana ` · 상태 관찰

## 분석 한계

이 기록의 관측값과 근거는 위 규칙 해시, 검증 조건 및 탐색 범위에 해당합니다. 개별 경로만으로 모든 발생 조건이나 과거 수정 위치를 확정할 수 없습니다. 제공되지 않은 실행·대상 정보는 확인 불가로 표시합니다.
