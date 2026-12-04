import type { Schemas } from "../api/client";

type Domain = Schemas["BoolField"] | Schemas["EnumField"] | Schemas["IntField"];
type Scalar = string | number | boolean;
function enumOption(domain: Schemas["EnumField"], id: string): string {
  const label = (key: string) =>
    domain.labels && Object.hasOwn(domain.labels, key)
      ? (domain.labels[key] ?? key)
      : key;
  const visible = label(id);
  // A source noun may itself be an enum ID such as "other".
  return domain.values.some((key) => key !== id && label(key) === visible)
    ? visible + " (" + id + ")"
    : visible;
}

export function DomainInput({
  name,
  domain,
  value,
  onChange,
}: {
  name: string;
  domain: Domain;
  value: Scalar;
  onChange: (v: Scalar) => void;
}) {
  return (
    <label className="field">
      {name}
      {domain.type === "int" ? (
        <input
          type="number"
          value={Number(value)}
          min={domain.min}
          max={domain.max}
          onChange={(e) => onChange(Number(e.target.value))}
        />
      ) : (
        <select
          aria-label={name}
          value={String(value)}
          onChange={(e) =>
            onChange(
              domain.type === "bool"
                ? e.target.value === "true"
                : e.target.value,
            )
          }
        >
          {(domain.type === "bool" ? ["true", "false"] : domain.values).map(
            (v) => (
              <option key={v} value={v}>
                {domain.type === "enum" ? enumOption(domain, v) : v}
              </option>
            ),
          )}
        </select>
      )}
    </label>
  );
}
