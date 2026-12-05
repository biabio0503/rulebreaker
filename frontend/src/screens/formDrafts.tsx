import {
  createContext,
  useContext,
  useId,
  useLayoutEffect,
  useState,
} from "react";
import { ApiError } from "../api/transport";

export const DraftRegistration = createContext<
  (id: string, message: string | null) => void
>(() => {});

// An explicit-add control owns its text. The Studio must still know when
// saving the committed model would omit an unfinished entry.
export function usePendingInput(message: string | null) {
  const register = useContext(DraftRegistration);
  const id = useId();
  useLayoutEffect(() => {
    if (!message) return;
    register(id, message);
    return () => register(id, null);
  }, [register, id, message]);
}

const groups: Record<string, string> = {
  id: "규칙 ID",
  actors: "참여자",
  state: "상태 변수",
  contribution: "기여",
  setup: "초기 배치",
  actions: "행동 규칙",
  game: "게임 정보",
  reward: "보상",
  invariants: "불변식",
  obligations: "검증 조건",
  outcomes: "승패 조건",
  normal_actions: "정상 행동",
  terminal: "종료 조건",
  endpoint: "비교 조건",
  normal_paths: "정상 행동 경로",
  context: "비교 상태",
};

export function mayLeaveDraft(hint?: string) {
  return !hint || window.confirm(hint + " 미반영 입력을 취소하고 이동할까요?");
}
export function ruleProblem(error: ApiError) {
  const [group, part, index] = error.path;
  if (group === "game" && part === "components" && typeof index === "number") {
    if (/at least 1 character/.test(error.message))
      return `구성 요소 ${index + 1}의 이름을 입력해 주세요.`;
    return `구성 요소 ${index + 1}의 이름을 1~120자의 문자열로 입력해 주세요.`;
  }
  if (group === "obligations" && typeof part === "number" && index === "source")
    return `검증 조건 ${part + 1}의 근거 문장을 입력해 주세요.`;
  const subject = groups[String(group)] ?? "규칙";
  const item = typeof part === "number" ? ` ${part + 1}` : "";
  if (/at least 1 character|Field required/.test(error.message))
    return `${subject}${item}의 필수 값을 입력해 주세요.`;
  if (/pattern|identifier/i.test(error.message))
    return `${subject}${item}의 식별자를 확인해 주세요. 영문 또는 밑줄로 시작하고 영문·숫자·밑줄을 사용하세요.`;
  if (/unknown|undefined|not declared/i.test(error.message))
    return `${subject}${item}에서 참조한 이름을 확인해 주세요. 선언된 변수나 행동 이름을 사용하세요.`;
  return `${subject}${item} 입력을 확인해 주세요. 오류 상세의 위치와 조건에 맞게 수정하세요.`;
}

export function RuleProblem({ error }: { error: ApiError }) {
  return (
    <div className="form-field-issue" role="alert">
      <strong>{ruleProblem(error)}</strong>
      <details>
        <summary>오류 상세</summary>
        <code>{error.path.join(" → ") || error.code}</code>
        <p>{error.message}</p>
      </details>
    </div>
  );
}

export function DraftNumber({
  label,
  value,
  onChange,
  min,
  max,
}: {
  label: string;
  value: number;
  onChange: (value: number) => void;
  min?: number;
  max?: number;
}) {
  const [empty, setEmpty] = useState(false);
  const [ended, setEnded] = useState(false);
  const id = useId();
  const hint = label + "에 숫자를 입력해 주세요.";
  usePendingInput(empty ? hint : null);
  return (
    <label className="field">
      <span>{label}</span>
      <input
        type="number"
        min={min}
        max={max}
        value={empty ? "" : value}
        aria-invalid={(empty && ended) || undefined}
        aria-describedby={empty && ended ? id : undefined}
        onChange={(e) => {
          const next = e.target.valueAsNumber;
          setEnded(false);
          setEmpty(!Number.isFinite(next));
          if (Number.isFinite(next)) onChange(next);
        }}
        onKeyDown={(e) => {
          if (e.key === "Escape") setEmpty(false);
        }}
        onBlur={() => setEnded(true)}
      />
      {empty && ended && (
        <span id={id} className="form-field-issue">
          {hint}
        </span>
      )}
    </label>
  );
}
