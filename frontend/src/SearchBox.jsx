import { useEffect, useRef, useState } from "react";

import { searchCompanies } from "./search";

function SearchBox({
  apiUrl,
  value,
  onChange, // (text) => void, called as the user types
  onSelect, // ({ symbol, name }) => void, called when a suggestion is chosen
  onSubmit, // () => void, called on Enter with nothing highlighted
  placeholder,
  inputClassName = "",
}) {
  const [suggestions, setSuggestions] = useState([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);

  const requestId = useRef(0);
  const selectedText = useRef(null);

  // Look up suggestions shortly after the user stops typing
  useEffect(() => {
    // Don't search again for the name we just filled in after a selection
    if (value === selectedText.current) return;

    const query = value.trim();
    if (query.length < 2) {
      setSuggestions([]);
      setOpen(false);
      return;
    }

    const id = ++requestId.current;
    const timer = setTimeout(async () => {
      const results = await searchCompanies(apiUrl, query);
      if (id !== requestId.current) return; // a newer search replaced this one
      setSuggestions(results);
      setActive(-1);
      setOpen(results.length > 0);
    }, 300);

    return () => clearTimeout(timer);
  }, [value, apiUrl]);

  const choose = (item) => {
    selectedText.current = item.name;
    requestId.current += 1; // drop any search still in flight
    setSuggestions([]);
    setOpen(false);
    onSelect(item);
  };

  const handleKeyDown = (e) => {
    if (e.key === "ArrowDown" && suggestions.length) {
      e.preventDefault();
      setOpen(true);
      setActive((i) => (i + 1) % suggestions.length);
    } else if (e.key === "ArrowUp" && suggestions.length) {
      e.preventDefault();
      setActive((i) => (i <= 0 ? suggestions.length - 1 : i - 1));
    } else if (e.key === "Enter") {
      if (open && active >= 0) {
        e.preventDefault();
        choose(suggestions[active]);
      } else {
        setOpen(false);
        onSubmit?.();
      }
    } else if (e.key === "Escape") {
      setOpen(false);
    }
  };

  return (
    <div className="relative flex-1">
      <input
        type="text"
        placeholder={placeholder}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={handleKeyDown}
        onFocus={() => suggestions.length > 0 && setOpen(true)}
        onBlur={() => setOpen(false)}
        autoComplete="off"
        role="combobox"
        aria-expanded={open}
        aria-autocomplete="list"
        className={`w-full p-4 rounded-xl bg-white/10 border border-white/20 outline-none ${inputClassName}`}
      />

      {open && (
        <ul
          role="listbox"
          className="absolute z-20 mt-2 w-full rounded-2xl border border-white/10 bg-slate-900/95 backdrop-blur-xl shadow-xl overflow-hidden"
        >
          {suggestions.map((s, i) => (
            <li
              key={s.symbol}
              role="option"
              aria-selected={i === active}
              // mousedown (not click) so it fires before the input loses focus
              onMouseDown={(e) => {
                e.preventDefault();
                choose(s);
              }}
              onMouseEnter={() => setActive(i)}
              className={`flex items-center justify-between gap-4 px-4 py-3 cursor-pointer ${
                i === active ? "bg-white/10" : ""
              }`}
            >
              <span className="truncate">{s.name}</span>
              <span className="shrink-0 text-xs text-slate-400">
                {s.symbol}
                {s.exchange ? ` • ${s.exchange}` : ""}
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default SearchBox;
