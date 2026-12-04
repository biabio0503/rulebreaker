/** Decode local rule and design-intent files under the compiler's UTF-8 byte limit. */
export async function readYamlFile(file: File): Promise<string> {
  if (file.size > 256 * 1024) {
    throw new Error("256 KiB 이하의 YAML 파일을 선택하세요.");
  }
  try {
    return new TextDecoder("utf-8", { fatal: true }).decode(
      await file.arrayBuffer(),
    );
  } catch {
    throw new Error(
      "파일을 읽을 수 없습니다. UTF-8 YAML 형식과 파일 접근 권한을 확인하세요.",
    );
  }
}

/** Convert a one-based YAML source span to UTF-16 offsets in the editor. */
export function yamlSelection(
  source: string,
  line: number,
  column: number,
): [number, number] | undefined {
  if (
    !Number.isInteger(line) ||
    line < 1 ||
    !Number.isInteger(column) ||
    column < 1
  )
    return;
  let row = 1;
  let start = 0;
  let end = source.length;
  for (const newline of source.matchAll(/\r\n|[\r\n\u0085\u2028\u2029]/g)) {
    if (row === line) {
      end = newline.index;
      break;
    }
    start = newline.index + newline[0].length;
    row++;
  }
  const points = [...source.slice(start, end)];
  if (row !== line || column > points.length + 1) return;
  return [start + points.slice(0, column - 1).join("").length, end];
}
