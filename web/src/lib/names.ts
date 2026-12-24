// Common Bangladeshi prefixes and titles. Mirrors backend/app/core/names.py.
const HONORIFICS = new Set(["md", "mohammad", "mohammed", "muhammad", "mohd", "mst", "most", "mosammat", "mosammot", "sk", "sheikh", "dr", "prof"]);

/** What to call someone: "Md. Karim Hasan" is Karim, not Md. */
export function givenName(fullName: string | null | undefined): string {
  const parts = (fullName ?? "").trim().split(/\s+/);
  while (parts.length > 1 && HONORIFICS.has(parts[0].toLowerCase().replace(/\.+$/, ""))) parts.shift();
  return parts[0];
}
