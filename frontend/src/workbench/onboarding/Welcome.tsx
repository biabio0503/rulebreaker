import { useRef, useState } from "react";
import type { Example, Project, Schemas } from "../../api/client";
import { ErrorBox, Icon } from "../../components/UI";
import { readYamlFile } from "../../readYaml";
import type { WorkspaceSeed } from "../context";
import { loadSample, type SampleId } from "./samples";
import "./welcome.css";

export function Welcome({
  projects,
  examples,
  connected,
  error,
  retry,
  create,
  open,
  library,
}: {
  projects: Project[];
  examples: Example[];
  connected: boolean;
  error: unknown;
  retry: () => void;
  create: (body: Schemas["Create"], seed?: WorkspaceSeed) => Promise<void>;
  open: (id: string) => void;
  library: () => void;
}) {
  const [creating, setCreating] = useState(false),
    [name, setName] = useState(""),
    [failure, setFailure] = useState<unknown>(),
    [pending, setPending] = useState(false);
  const file = useRef<HTMLInputElement>(null),
    lock = useRef(false);
  async function act(work: () => Promise<void>) {
    if (lock.current) return;
    lock.current = true;
    setPending(true);
    setFailure(undefined);
    try {
      await work();
    } catch (err) {
      setFailure(err);
    } finally {
      lock.current = false;
      setPending(false);
    }
  }
  function sample(id: SampleId) {
    void act(async () => {
      const { body, seed } = await loadSample(id);
      await create(body, seed);
    });
  }
  const disabled = !connected || pending;
  return (
    <div className="rb-welcome">
      <header className="rb-toolbar">
        <span className="rb-brand">
          <img src={new URL("../../brand.svg", import.meta.url).href} alt="" />
          RuleBreak
        </span>
        <span className="rb-project">규칙 디버거</span>
        <button onClick={library}>프로젝트 관리</button>
      </header>
      <main id="workspace-content" tabIndex={-1}>
        <div className="rb-w-intro">
          <p className="rb-crumb">
            <Icon name="folder" size={14} /> RuleBreak / 시작
          </p>
          <h1>행사·보드게임 규칙 디버거</h1>
          <p>
            규칙을 분석해 설계 계약이 깨지는 행동 순서를 찾고, 반례를 한 단계씩
            재생하세요.
          </p>
        </div>
        {(error != null || failure != null) && (
          <div className="rb-w-error">
            <ErrorBox error={failure ?? error} />
            {error != null && <button onClick={retry}>연결 다시 시도</button>}
          </div>
        )}
        <section className="rb-feature">
          <div>
            <span className="rb-kicker">
              <Icon name="book" size={15} />
              대표 예제 · 행사 운영
            </span>
            <h2>행사 참가비 환불</h2>
            <p>
              참가자가 납부 후 취소하면 잔액은 1만큼 늘어야 합니다. 취소 규칙과
              설계 계약을 열어 실제 지급액을 검증하세요.
            </p>
            <button
              className="primary"
              disabled={disabled}
              onClick={() => sample("refund")}
            >
              <Icon name="arrow" size={15} />
              환불 예제 열기
            </button>
          </div>
          <div className="rb-contract-preview">
            <small>검증할 계약 · refund_amount</small>
            <code>{"post_cash == pre_cash + 1"}</code>
            <span>
              적용 행동 <b>cancel</b>
            </span>
          </div>
        </section>
        <div className="rb-open-actions">
          <button disabled={disabled} onClick={() => setCreating((v) => !v)}>
            <Icon name="plus" size={15} />새 프로젝트
          </button>
          <button disabled={disabled} onClick={() => file.current?.click()}>
            <Icon name="folder" size={15} />
            YAML 열기
          </button>
          <input
            hidden
            ref={file}
            type="file"
            accept=".yaml,.yml"
            aria-label="시작 화면 YAML 파일"
            onChange={(e) => {
              const picked = e.target.files?.[0];
              e.target.value = "";
              if (picked)
                void act(async () => {
                  const source = await readYamlFile(picked);
                  await create({
                    name:
                      picked.name.replace(/\.ya?ml$/i, "").slice(0, 120) ||
                      "YAML 프로젝트",
                    source,
                  });
                });
            }}
          />
        </div>
        {creating && (
          <form
            className="rb-new"
            onSubmit={(e) => {
              e.preventDefault();
              if (name.trim()) void act(() => create({ name: name.trim() }));
            }}
          >
            <label>
              프로젝트 이름
              <input
                autoFocus
                required
                maxLength={120}
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </label>
            <button className="primary" disabled={disabled || !name.trim()}>
              만들기
            </button>
          </form>
        )}
        <section className="rb-library">
          <h2>예제 라이브러리</h2>
          <button disabled={disabled} onClick={() => sample("vip")}>
            <Icon name="verify" />
            <strong>축제 VIP 초대 입장</strong>
            <span>티켓과 초대장의 정상 예외 · 설계 계약 2개</span>
            <Icon name="arrow" size={15} />
          </button>
          {examples.map((x) => (
            <button
              key={x.id}
              disabled={disabled}
              aria-label={x.name + " 열기"}
              onClick={() =>
                void act(() => create({ name: x.name, example_id: x.id }))
              }
            >
              <Icon name="box" />
              <strong>{x.name}</strong>
              <span>{x.description}</span>
              <Icon name="arrow" size={15} />
            </button>
          ))}
        </section>
        <details className="rb-w-details">
          <summary>저장된 프로젝트 · {projects.length}</summary>
          {projects.length ? (
            projects.map((p) => (
              <button key={p.id} disabled={disabled} onClick={() => open(p.id)}>
                {p.name} · {p.head_id?.slice(0, 8) ?? "첫 저장 전"}
              </button>
            ))
          ) : (
            <p>저장된 프로젝트가 없습니다.</p>
          )}
        </details>
        <details className="rb-w-details">
          <summary>빠른 시작 · 작성 도움말</summary>
          <ol>
            <li>
              환불 예제를 열고 설계 계약에서 취소 후 잔액 조건을 확인하세요.
            </li>
            <li>
              분석 실행 후 발견과 타임라인에서 같은 수의 행동과 상태를
              확인하세요.
            </li>
            <li>규칙 편집에서 효과를 고치고 동일 조건으로 재검증하세요.</li>
          </ol>
          <p>
            모델은 버전 저장으로 보관합니다. 별도 설계 의도는 계약 탭에서 내보낼
            수 있습니다.
          </p>
          <a
            href="https://github.com/biabio0503/rulebreaker"
            target="_blank"
            rel="noreferrer"
          >
            RuleBreak GitHub
          </a>
        </details>
      </main>
      <footer className="rb-status" role="status">
        <span>
          {pending
            ? "프로젝트를 여는 중…"
            : connected
              ? "로컬 API 연결됨"
              : error
                ? "로컬 API 연결 실패"
                : "로컬 API 연결 확인 중…"}
        </span>
      </footer>
    </div>
  );
}
