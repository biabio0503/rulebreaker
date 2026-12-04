import { useState } from "react";
import type { Example, Project, Revision, Schemas } from "../api/client";
import {
  Badge,
  Empty,
  Icon,
  Inspector,
  Intro,
  Metric,
  Panel,
  formatDate,
  type IconName,
} from "../components/UI";

type Props = {
  projects: Project[];
  examples: Example[];
  selected: Project | null;
  revision: Revision | null;
  runs: Schemas["JobSummary"][];
  busy: boolean;
  create: (body: Schemas["Create"]) => Promise<void>;
  open: (id: string) => void;
};
const art: Record<string, [IconName, string, string]> = {
  "club-attendance": ["club", "cyan", "출석 · 보너스"],
  "quest-receipt": ["quest", "violet", "게임 · 보상"],
  "volunteer-points": ["volunteer", "amber", "봉사 · 기여"],
};
export default function Dashboard({
  projects,
  examples,
  selected,
  revision,
  runs,
  busy,
  create,
  open,
}: Props) {
  const [newName, setName] = useState(""),
    [creating, setCreating] = useState(false);
  return (
    <div className="workarea">
      <main className="canvas">
        <Intro
          eyebrow="WORKSPACE / OVERVIEW"
          title="워크스페이스"
          description="규칙을 열고, 같은 기여에서 보상이 어떻게 달라지는지 확인하세요."
          actions={
            <button className="primary" onClick={() => setCreating((v) => !v)}>
              <Icon name="plus" size={16} />새 프로젝트
            </button>
          }
        />
        {creating && (
          <form
            className="inline-form"
            onSubmit={async (e) => {
              e.preventDefault();
              await create({ name: newName.trim() });
              setCreating(false);
              setName("");
            }}
          >
            <label>
              프로젝트 이름
              <input
                value={newName}
                onChange={(e) => setName(e.target.value)}
                maxLength={120}
                autoFocus
                required
              />
            </label>
            <button className="primary" disabled={!newName.trim() || busy}>
              만들기
            </button>
          </form>
        )}
        <section className="section">
          <div className="section-title">
            <h2>예제로 시작</h2>
            <span className="count">{examples.length}</span>
          </div>
          <div className="example-grid">
            {examples.map((example) => {
              const [icon, tone, tag] = art[example.id] ?? [
                "box",
                "cyan",
                "규칙",
              ];
              return (
                <button
                  key={example.id}
                  className={"example " + tone}
                  aria-label={example.name + " 열기"}
                  disabled={busy}
                  onClick={() =>
                    void create({ name: example.name, example_id: example.id })
                  }
                >
                  <div className="card-visual">
                    <span className="card-icon">
                      <Icon name={icon} size={29} />
                    </span>
                    <span className="visual-track"></span>
                  </div>
                  <div className="card-copy">
                    <span className="card-tag">{tag}</span>
                    <h3>{example.name}</h3>
                    <p>{example.description}</p>
                    <span className="card-open">
                      예제 열기 <Icon name="arrow" size={14} />
                    </span>
                  </div>
                </button>
              );
            })}
          </div>
        </section>
        <Panel
          title="내 프로젝트"
          trail={<span className="muted">{projects.length}개</span>}
        >
          {projects.length === 0 ? (
            <Empty title="아직 저장된 프로젝트가 없습니다">
              위 예제를 열거나 새 프로젝트를 만드세요.
            </Empty>
          ) : (
            projects.map((p) => (
              <button
                className="list-item"
                onClick={() => open(p.id)}
                key={p.id}
              >
                <span className="tile-icon">
                  <Icon name="folder" />
                </span>
                <span className="list-body">
                  <strong>{p.name}</strong>
                  <small>{formatDate(p.created_at)}</small>
                </span>
                <Badge>{p.head_id ? "저장됨" : "초안 없음"}</Badge>
                <Icon name="chevron" size={13} />
              </button>
            ))
          )}
        </Panel>
      </main>
      <Inspector>
        <h3>선택한 프로젝트</h3>
        {selected ? (
          <>
            <strong className="rail-value">{selected.name}</strong>
            <Metric
              name="저장 버전"
              value={selected.head_id?.slice(0, 8) || "없음"}
            />
            <Metric name="최근 실행" value={runs.length} />
            {revision && (
              <Metric name="보호 시나리오" value={revision.goldens.length} />
            )}
          </>
        ) : (
          <p>
            프로젝트를 열면 규칙 버전과 최근 실행 상태를 확인할 수 있습니다.
          </p>
        )}
        <hr />
        <h3>규칙 검증 흐름</h3>
        <ol className="flow-list">
          <li>
            <Icon name="studio" />
            <div>
              <strong>규칙 작성</strong>
              <small>폼 또는 YAML로 모델 정의</small>
            </div>
          </li>
          <li>
            <Icon name="hunter" />
            <div>
              <strong>경로 비교</strong>
              <small>동일 기여에서 보상 격차 탐색</small>
            </div>
          </li>
          <li>
            <Icon name="verify" />
            <div>
              <strong>수정 검증</strong>
              <small>정상 보존과 새 반례 확인</small>
            </div>
          </li>
        </ol>
      </Inspector>
    </div>
  );
}
