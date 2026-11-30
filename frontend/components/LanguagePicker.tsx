"use client";

import { Check, ChevronDown, Languages } from "lucide-react";
import { useEffect, useId, useRef, useState, type KeyboardEvent } from "react";
import { useI18n } from "@/lib/i18n";
import { LANGUAGES, languageInfo, type Language } from "@/lib/languages";

type Props = { onChange: (language: Language) => void };

export function LanguagePicker({ onChange }: Props) {
  const { t, language } = useI18n();
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const listId = useId();
  const rootRef = useRef<HTMLDivElement>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const optionRefs = useRef<(HTMLLIElement | null)[]>([]);
  const current = languageInfo(language);

  useEffect(() => {
    if (!open) return;
    setActive(Math.max(0, LANGUAGES.findIndex((option) => option.code === language)));
    const closeOnOutside = (event: MouseEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", closeOnOutside);
    return () => document.removeEventListener("mousedown", closeOnOutside);
  }, [open, language]);

  useEffect(() => {
    if (open) optionRefs.current[active]?.focus();
  }, [open, active]);

  function choose(code: Language) {
    onChange(code);
    setOpen(false);
    buttonRef.current?.focus();
  }

  function onKeyDown(event: KeyboardEvent<HTMLUListElement>) {
    const last = LANGUAGES.length - 1;
    const moves: Record<string, () => number> = {
      ArrowDown: () => Math.min(active + 1, last),
      ArrowUp: () => Math.max(active - 1, 0),
      Home: () => 0,
      End: () => last,
    };
    if (moves[event.key]) {
      event.preventDefault();
      setActive(moves[event.key]());
    } else if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      choose(LANGUAGES[active].code);
    } else if (event.key === "Escape") {
      setOpen(false);
      buttonRef.current?.focus();
    } else if (event.key === "Tab") {
      setOpen(false);
    }
  }

  return (
    <div ref={rootRef} className="relative">
      <button
        ref={buttonRef}
        id="language-picker"
        type="button"
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={listId}
        aria-label={`${t("languageLabel")}: ${current.nativeName}`}
        onClick={() => setOpen((value) => !value)}
        className="flex min-h-11 items-center gap-2 rounded-full border border-[var(--outline)] bg-white px-3 text-sm text-slate-700 hover:bg-[var(--mint)]"
      >
        <Languages size={18} className="text-[var(--secondary-text)]" aria-hidden="true" />
        <span lang={language}>{current.nativeName}</span>
        <ChevronDown
          size={16}
          aria-hidden="true"
          className={`text-[var(--secondary-text)] motion-safe:transition-transform ${open ? "rotate-180" : ""}`}
        />
      </button>
      {open && (
        <ul
          id={listId}
          role="listbox"
          aria-label={t("languageLabel")}
          onKeyDown={onKeyDown}
          className="absolute right-0 z-30 mt-2 max-h-[70vh] w-64 overflow-y-auto rounded-2xl border border-[var(--outline)] bg-white p-1.5 shadow-xl"
        >
          {LANGUAGES.map((option, index) => {
            const selected = option.code === language;
            return (
              <li
                key={option.code}
                ref={(element) => {
                  optionRefs.current[index] = element;
                }}
                role="option"
                aria-selected={selected}
                tabIndex={-1}
                lang={option.code}
                onClick={() => choose(option.code)}
                onMouseEnter={() => setActive(index)}
                className={`flex min-h-11 cursor-pointer items-center justify-between gap-3 rounded-xl px-3 text-[15px] outline-none ${
                  index === active ? "bg-[var(--mint)]" : ""
                } ${selected ? "font-semibold text-[var(--primary)]" : "text-slate-700"}`}
              >
                <span>{option.nativeName}</span>
                <span className="flex items-center gap-2 text-xs text-[var(--secondary-text)]" lang="en">
                  {option.englishName !== option.nativeName && option.englishName}
                  {selected && <Check size={16} className="text-[var(--primary)]" aria-hidden="true" />}
                </span>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
