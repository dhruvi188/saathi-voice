# Languages

Saathi supports eleven languages end to end: the user can speak, read the interface and hear replies in each.

| Code | Language | Native name | Sarvam code | Main demo cities |
|---|---|---|---|---|
| `en` | English | English | `en-IN` | all |
| `hi` | Hindi | हिन्दी | `hi-IN` | Delhi, Patna |
| `bn` | Bengali | বাংলা | `bn-IN` | Kolkata |
| `mr` | Marathi | मराठी | `mr-IN` | Pune, Mumbai |
| `te` | Telugu | తెలుగు | `te-IN` | Hyderabad |
| `ta` | Tamil | தமிழ் | `ta-IN` | Chennai |
| `gu` | Gujarati | ગુજરાતી | `gu-IN` | Ahmedabad, Rajkot, Surat, Vadodara |
| `kn` | Kannada | ಕನ್ನಡ | `kn-IN` | Bengaluru |
| `ml` | Malayalam | മലയാളം | `ml-IN` | Kochi |
| `or` | Odia | ଓଡ଼ିଆ | `od-IN` | Bhubaneswar |
| `pa` | Punjabi | ਪੰਜਾਬੀ | `pa-IN` | Amritsar |

These are the languages where Sarvam supports both speech-to-text (Saaras v4) and read-aloud (Bulbul v3).
Together they cover the first language of the large majority of people in India. The language picker shows each
language in its own script, and the chosen language drives the UI, speech recognition, the reply and read-aloud.
People can mix languages in one sentence: speech-to-text runs in `codemix` mode, and the emergency detector and
hospital search check every language's words regardless of the selected one.

## What a language consists of

**Backend pack** — `backend/app/locales/<code>.json`, loaded automatically by `app/locales/__init__.py`:

| Field | Used by |
|---|---|
| `code`, `name`, `native_name` | request validation (`LANGUAGE_PATTERN`), `GET /api/v1/languages`, the system prompt ("Reply in Tamil (தமிழ்)") |
| `bcp47` | Sarvam speech-to-text and read-aloud (`od-IN` for Odia, as Sarvam spells it) |
| `replies.emergency` | the fixed reply shown with the 108 / 112 card when the AI cannot answer during an emergency |
| `replies.refusal`, `replies.no_answer` | fixed replies when the model declines or returns nothing |
| `emergency_phrases` | `app/safety/emergency.py`: native script and common romanised forms, matched as substrings after Unicode normalisation |
| `treatment_terms` | hospital search: words people say mapped to demo specialties (for example "ಮೊಣಕಾಲು" or "knee" → Orthopaedics) |
| `city_aliases` | hospital search: city names in the language's script and old names (Madras, Calcutta, Bombay); a name followed by a case suffix (சென்னையில், ಬೆಂಗಳೂರಿನಲ್ಲಿ) still matches |

**Frontend dictionary** — `frontend/lib/i18n/<code>.ts`, a `Dictionary` with every key of `en.ts`; the
TypeScript build fails if a key is missing. The list of languages, their native names and browser locales lives
in `frontend/lib/languages.ts`.

The answer models (Claude, Gemini, Groq's open model, Sarvam-105B) are multilingual; the system prompt only names the reply language.

## Matching rules

All matching (emergency phrases, treatment words, city names) goes through `app/core/text.py`
`normalize_text`: Unicode NFC (so precomposed and decomposed nukta letters such as Bengali য়, Gurmukhi ਸ਼ and
Odia ଡ଼ compare equal), zero-width joiners removed (Telugu and Kannada text often carries U+200C), case folding
and collapsed spaces. Emergency phrases and treatment words match as substrings. City names match a whole
word, a word that starts with the name, or a word that starts with the name minus its final vowel sign
(ಬೆಂಗಳೂರು → ಬೆಂಗಳೂರಿನಲ್ಲಿ), then a close spelling. Stems shorter than 4 characters are never used.

## Checks that keep languages honest

- `backend/tests/test_locales.py` runs on every pack: code and BCP-47 format, 108 / 112 in the emergency reply,
  14555 in the fixed replies, at least 15 emergency phrases, no phrase shorter than 4 characters (short ones
  match inside ordinary words), every phrase actually detected, and treatment words and city aliases pointing
  at specialties and cities that exist in the demo directory.
- The same file checks that `frontend/lib/languages.ts` lists exactly the backend's packs.
- `backend/tests/safety/test_emergency_languages.py` holds everyday sentences written independently of the
  packs ("my father has chest pain", "mother has fainted", "can't breathe") in each language, plus ordinary
  questions that must not raise an alarm.
- `backend/tests/core/test_text.py` and `tests/providers/test_demo_hospitals.py` cover the normalisation and
  city-suffix rules.
- `backend/evals/scenarios.json` includes live-model scenarios in Tamil, Bengali, Telugu, Marathi and Kannada.

## Adding a language

1. Check Sarvam supports it for both speech-to-text and read-aloud (see [providers.md](providers.md)).
2. Copy `backend/app/locales/hi.json` to `<code>.json`, set `code`, `name`, `native_name` and `bcp47`, and
   translate the three replies (keep 108, 112 and 14555).
3. Write at least 25 emergency phrases with someone who speaks the language: native script plus common romanised
   spellings; verb stems for poisoning ("poison + ate/drank"), never bare words like "pain" or "blood".
4. Add treatment words and city aliases, and fictional demo hospitals for the region in
   `backend/app/data/demo_hospitals.json` if none exist.
5. Add the language to `frontend/lib/languages.ts` and create `frontend/lib/i18n/<code>.ts` from `en.ts`.
6. Add everyday emergency sentences to `test_emergency_languages.py` and an eval scenario.
7. Run `make test` and `make e2e`.

## Quality and known gaps

- The Bengali, Marathi, Telugu, Tamil, Kannada, Malayalam, Odia and Punjabi interface text, fixed replies and
  emergency phrases were machine-assisted. They follow the tone of the Hindi and Gujarati text, but each should
  be reviewed by a native speaker before real users rely on them, emergency phrases first.
- Treatment words for "stone" (पथरी, ਪੱਥਰੀ, পাথর) send gallstones to Urology, because a specialist always ranks
  above General Surgery. Saathi's card still says to confirm with the hospital.
- Substring matching misses phrasing with words in between ("chest is paining a lot"). The model also handles
  emergencies through the system prompt, so the detector is a backstop, not the only line.
- Urdu, Assamese, Konkani and other languages Sarvam can transcribe are not offered yet: Bulbul cannot read them
  aloud, and Urdu also needs a right-to-left layout.
- Device fonts render the scripts. Current Android, iOS, macOS and Windows ship fonts for all eleven; older
  devices may lack Odia or Malayalam fonts.

## Native-speaker review list

The translators flagged these for review first (emergency phrases before UI wording):

- **Bengali:** phrases that can also fire on calm text (দম বন্ধ হয়ে, শ্বাসকষ্ট, অজ্ঞান, খিঁচুনি, মরতে চাই also matching
  মরতে চাই না); idioms কথা জড়িয়ে, মুখ বেঁকে, গলায় দড়ি; romanised ogyan / attohotta / khichuni.
- **Odia** (lowest confidence): seizure phrases ଫିଟ୍ସ ଆସ, ମିର୍ଗୀ ଆସ; chest pain ଛାତିରେ ଦରଜ, ଛାତି ବିନ୍ଧ; no slurred-speech
  phrase yet; UI words ଥାଉ (cancel), ଚାରିକୋଣିଆ ବଟନ୍.
- **Marathi:** छातीत जड (may be too broad); colloquial फेफरं आल, आकडी आल, लुळा पड; "ॲम्ब्युलन्स" in the emergency reply
  (रुग्णवाहिका is the alternative); short treatment words हाड, बाळ.
- **Punjabi:** ਗਸ਼ ਪੈ, ਦੰਦਲ ਪੈ, ਸਪਰੇਅ ਪੀ, ਸਲਫਾਸ ਖਾ, ਮੂੰਹ ਵਿੰਗਾ; the ਸਤ ਸ੍ਰੀ ਅਕਾਲ greeting on the home screen. Spellings such as
  ਬੇਹੋਸ and ਨਹੀ without the dot are deliberate so both spellings match.
- **Telugu:** ఊపిరి అందట, స్పృహలో లే, సొమ్మసిల్ల, నోట్లో నురుగ, బతకాలని లేదు; Secunderabad listed as a Hyderabad alias.
- **Tamil:** brand spelling சாத்தி (chosen to avoid சாதி, caste); colloquial மயக்கம் போட்டு, கை கால் விழுந், முகம் கோண; சாகணும்
  may fire on figurative speech.
- **Kannada:** ಸೆಳವು vs ಸೆಳೆತ for seizure; ಮೂರ್ಛೆ ಬಿದ್ದ, ಮುಖ ಸೊಟ್ಟ, ಸಾಯಬೇಕು ಅನ; short romanised kannu, moole.
- **Malayalam:** ജന്നി വന്ന, ചുഴലി വന്ന for seizure; മുഖം കോടി, നാക്ക് കുഴയ; പനി (fever) also matches inside
  കമ്പനി (company), only affecting hospital-search ranking; "{language} ഭാഷയിൽ" grammar.
