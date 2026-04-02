# Strategia i roadmapa

## Ten tydzień

**Testy integracyjne** — 20–30 wiadomości z oczekiwanymi wynikami, żeby można było tuningować prompty bez regresji.

**Autoryzacja** — zabezpieczyć API przed dostępem z zewnątrz.

**CI/CD** — GitHub Actions + deploy jednym `git push`.

## Najbliższy miesiąc

**Prawdziwe źródła wiadomości** — SMS (Twilio), email (IMAP), voicemail (ElevenLabs scribe). Wspólny interfejs `IncomingMessage` niezależnie od kanału.

**Router modeli LLM** — kierowanie prostych zgłoszeń do tańszych modeli, złożonych do droższych. Potencjalnie ~60% oszczędności.

**PostgreSQL + pgvector** — similarity search po embeddingach, żeby skalować się powyżej 100k issues.

**Multi-tenant** — jeden deployment, wiele wspólnot. Izolacja danych i reguł per budynek.

**WebSocket** — real-time push zamiast pollingu.

## Najtrudniejsze problemy

**Grupowanie przy skali** — przy 50+ issues context window się zapełnia. Trzeba pre-filtrować embeddingami (top 10), a potem dać LLM do decyzji. Ryzyko false negatives → duplikaty. Zabezpieczenie: okresowy job deduplikujący.

**Jakość voicemail** — słabe nagrania dają niski confidence. Kaskada: ElevenLabs scribe → Whisper large-v3 → ręczna weryfikacja.

**Zbieżność feedback loop** — reguły mogą się wzajemnie wykluczać. Potrzebne wykrywanie konfliktów i limit aktywnych reguł.

**Koszt vs trafność** — Opus jest 5x droższy od Sonneta, a próg przełączania jest arbitralny. Potrzebne pomiary trafności per model i A/B testy.
