import axios from "axios";

// Ask the backend for companies matching a name or ticker.
// Never throws: on any failure it returns an empty list.
export async function searchCompanies(apiUrl, query) {
  try {
    const res = await axios.get(`${apiUrl}/search`, { params: { q: query } });
    return Array.isArray(res.data) ? res.data : [];
  } catch {
    return [];
  }
}

// Turn whatever the user typed (a company name or a ticker) into a ticker.
// An exact ticker match wins; otherwise the top result; if the search finds
// nothing, the text is used as-is as a ticker.
export async function resolveSymbol(apiUrl, text) {
  const raw = text.trim();
  const upper = raw.toUpperCase();

  const results = await searchCompanies(apiUrl, raw);
  const exact = results.find((r) => r.symbol.toUpperCase() === upper);
  const best = exact ?? results[0];

  return (best?.symbol ?? upper).toUpperCase();
}
