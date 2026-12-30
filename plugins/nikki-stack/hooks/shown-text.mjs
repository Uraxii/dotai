/** Makes control and format characters visible, and removes the middle of a long text. */
export function shown(text, limit) {
  const safe = text.replace(/[\p{Cc}\p{Cf}\u2028\u2029]/gu,
    (char) => `<U+${char.codePointAt(0).toString(16).toUpperCase().padStart(4, '0')}>`);
  if (safe.length <= limit) return safe;
  const tail = Math.floor(limit / 4);
  return `${safe.slice(0, limit - tail)} [... ${safe.length - limit} more characters] ${safe.slice(-tail)}`;
}
