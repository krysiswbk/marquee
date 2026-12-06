import unittest
from pathlib import Path


ROOT = Path(__file__).parents[1]
MENU = (ROOT / "output/kiosk-menu.js").read_text()
SCREENS = (ROOT / "output/screens.css").read_text()
INDEX = (ROOT / "output/index.html").read_text()


class KioskNowPlayingSurfaceContractTests(unittest.TestCase):
    def test_plex_uses_the_authoritative_payload_for_every_lifecycle_state(self):
        self.assertIn("nowPlaying = payload", MENU)
        self.assertIn("view === 'plex'", MENU)
        self.assertIn("nowPlaying?.playing === true", MENU)
        self.assertIn("const state = String(nowPlaying?.state || '').toLowerCase()", MENU)
        self.assertIn("const availability = String(nowPlaying?.availability || '').toLowerCase()", MENU)
        self.assertIn("state === 'stale'", MENU)
        self.assertIn("state === 'stopped'", MENU)
        self.assertIn("Nothing is playing", MENU)
        self.assertIn("Media service unavailable", MENU)
        self.assertIn("state:'idle'", MENU)
        # No selected browse item may replace an authoritative Plex response.
        self.assertIn("if (interrupted || view === 'plex') return payload; if (!view) return {playing:false", MENU)

    def test_explicit_plex_destination_renders_identity_and_progress_from_payload(self):
        self.assertIn("const plexActive = view === 'plex' && nowPlaying?.playing === true", MENU)
        self.assertIn("if (interrupted || view === 'plex') return payload; if (!view) return {playing:false", MENU)
        self.assertIn("progressState = window.MarqueeNowPlayingProgress.reconcile(d, progressState", INDEX)
        self.assertIn("render(d);", INDEX)
        self.assertIn("const kioskPlaybackActive = LIVE_SURFACE && ATTENTION_DISPLAY === 'kiosk'", MENU)
        self.assertIn("document.body.classList.toggle('kiosk-playback-active', kioskPlaybackActive)", MENU)

    def test_idle_unavailable_surface_does_not_reuse_media_identity(self):
        self.assertIn("No previous title or artwork is retained here", MENU)
        self.assertNotIn("nowPlaying.title", MENU)
        self.assertNotIn("nowPlaying.key", MENU)
        self.assertIn("data-kiosk-retry", MENU)

    def test_idle_composition_is_concise_and_weather_is_grouped(self):
        self.assertIn("const unavailableMark = unavailable || stale ?", MENU)
        self.assertIn("const weatherLabels = ['Temperature', 'Conditions', 'Feels like', 'High and low']", MENU)
        self.assertIn('class="kiosk-weather-separator" aria-hidden="true"', MENU)
        self.assertIn('class="kiosk-weather-fact" aria-label=', MENU)
        self.assertNotIn("Nothing needs your attention right now", MENU)
        self.assertNotIn("The room is quiet. Choose Home", MENU)
        self.assertIn("display:inline-block;width:fit-content;max-width:100%", SCREENS)
        self.assertIn(".now-playing-surface .kiosk-now-playing-head h1:focus-visible", SCREENS)
        self.assertIn("html[data-kiosk-theme=plex] body .now-playing-surface .kiosk-now-playing-head h1:focus-visible{text-decoration-color:#ffe278}", SCREENS)
        self.assertIn("outline-offset:7px", SCREENS)
        self.assertIn("idle-weather-feels", MENU)
        self.assertIn("Feels like", MENU)

    def test_kiosk_playback_removes_technical_primary_metadata_and_bounds_art(self):
        self.assertIn("const kioskPlayback = LIVE_SURFACE && ATTENTION_DISPLAY === 'kiosk';", INDEX)
        self.assertIn("!kioskPlayback && c.showMediaInfo !== false", INDEX)
        self.assertIn("!kioskPlayback && shown.has('ratings')", INDEX)
        self.assertIn("!kioskPlayback && shown.has('stream')", INDEX)
        self.assertIn("body.kiosk-now-playing .stage", SCREENS)
        self.assertIn("body.kiosk-now-playing .stage,body.kiosk-playback-active .stage", SCREENS)
        self.assertIn("grid-template-areas:\"category poster\"", SCREENS)
        self.assertIn("body.kiosk-now-playing .b-poster", SCREENS)
        self.assertIn("body.kiosk-now-playing .b-streetframe,body.kiosk-now-playing .b-nowplaying,body.kiosk-playback-active .b-streetframe,body.kiosk-playback-active .b-nowplaying{display:none!important;}", SCREENS)
        self.assertIn("width:min(18vw,260px);height:auto;max-height:min(44vh,390px);aspect-ratio:2/3", SCREENS)
        self.assertIn("body.kiosk-playback-active .b-streetframe,body.kiosk-playback-active .b-nowplaying", SCREENS)
        self.assertIn("body.kiosk-playback-active .stage > .b-identity", SCREENS)
        self.assertIn("body.kiosk-playback-active .b-progress", SCREENS)
        self.assertIn("body.kiosk-now-playing .stage > .b-identity", SCREENS)
        self.assertIn("position:static!important;inset:auto!important;grid-area:auto!important", SCREENS)
        self.assertIn("body.kiosk-now-playing .b-poster,", SCREENS)
        self.assertIn("body.kiosk-now-playing .b-progress,", SCREENS)
        self.assertIn("body.kiosk-now-playing .b-device,", SCREENS)
        self.assertIn("body.kiosk-playback-active .stage > .b-identity", SCREENS)
        self.assertIn("body.kiosk-playback-active .b-poster", SCREENS)
        self.assertIn("body.kiosk-now-playing .b-poster,body.kiosk-playback-active .b-poster", SCREENS)
        self.assertIn("body.kiosk-now-playing .b-progress,body.kiosk-playback-active .b-progress", SCREENS)
        self.assertIn("body.kiosk-now-playing .b-device,body.kiosk-now-playing .b-viewer", SCREENS)
        self.assertIn("body.kiosk-now-playing .b-device *,body.kiosk-playback-active .b-device *", SCREENS)

    def test_now_playing_titles_and_summaries_are_not_clamped(self):
        self.assertIn("body.kiosk-now-playing .stage,body.kiosk-playback-active .stage{grid-template-columns", SCREENS)
        self.assertIn("align-content:start;column-gap:clamp(28px,4vw,72px);overflow-x:hidden;overflow-y:auto", SCREENS)
        self.assertIn("body.kiosk-now-playing .title,body.kiosk-playback-active .title{display:block;-webkit-line-clamp:unset", SCREENS)
        self.assertIn("body.kiosk-now-playing .plot,body.kiosk-playback-active .plot{display:block;-webkit-line-clamp:unset", SCREENS)
        self.assertIn('"meta poster" "plot poster" "progress poster" "device device"', SCREENS)
        self.assertNotIn("body.kiosk-playback-active .b-plot,body.kiosk-playback-active .b-ratings", SCREENS)

    def test_idle_plex_kiosk_has_explicit_synthwave_theme(self):
        self.assertIn("body.brain-live:not(.kiosk-xbox-now-playing) .kiosk-section.now-playing-surface", SCREENS)
        self.assertIn("background-color:#100b22", SCREENS)
        self.assertIn(".kiosk-now-playing-head>p:first-child,.kiosk-weather-separator){color:#ff4fc8!important}", SCREENS)

    def test_street_now_playing_has_one_bounded_screening_composition(self):
        self.assertEqual(SCREENS.count("/* Street playback reserves the full clock/weather height before genres."), 1)
        self.assertIn('grid-template-areas:"clock weather ." "category category ." "identity identity ." "meta meta ." "plot plot ."', SCREENS)
        self.assertIn("grid-template-columns:minmax(0,30vw) minmax(0,28vw) minmax(0,1fr)", SCREENS)
        self.assertIn(".b-clock .clock{white-space:nowrap}", SCREENS)
        self.assertIn(".b-category{grid-area:category;width:var(--street-lane-width)}", SCREENS)
        self.assertIn(".b-identity{\n  grid-area:identity;max-height:", SCREENS)
        self.assertIn(".b-plot{\n  grid-area:plot;min-height:0;height:auto!important;overflow-y:auto", SCREENS)
        self.assertIn(".b-streetframe{\n  display:block!important", SCREENS)
        self.assertIn(".b-nowplaying{\n  display:block!important", SCREENS)
        self.assertIn(".b-progress{\n  position:fixed!important;inset:auto auto calc(var(--kiosk-lower-safe-area) + 8px)", SCREENS)
        self.assertNotIn("body.kiosk-now-playing[data-template=street] .stage{display:block;padding:0;}", SCREENS)

    def test_authoritative_apparent_temperature_accepts_numeric_strings_only(self):
        self.assertIn("weather?.apparent_temperature == null || weather.apparent_temperature === ''", INDEX)
        self.assertIn("const apparent = Number(weather.apparent_temperature)", INDEX)
        self.assertIn("apparent - temperature > 5", INDEX)
        self.assertIn("parseApparentTemperature(lastWx)", INDEX)
        self.assertIn("Number.isFinite(apparentTemperature)", INDEX)
        weather_channel = (ROOT / "output/weather-channel.js").read_text()
        self.assertIn("window.MarqueeApparentTemperature", weather_channel)
        self.assertIn("Number.isFinite(apparentTemperature)", weather_channel)

    def test_synthwave_unavailable_and_retry_states_match_the_suite_palette(self):
        self.assertIn(".kiosk-state-mark:is(.is-stale,.is-partial,.is-error,.is-unavailable,.is-disconnected){color:#ff70d2", SCREENS)
        self.assertIn(".kiosk-retry{border-color:#ff4fc8!important;background:#291542!important;color:#ff8cdd!important}", SCREENS)

    def test_sky_summary_cards_fit_landscape_kiosk_stage(self):
        self.assertIn("@media(min-width:701px) and (min-aspect-ratio:4/3) and (max-height:1399px)", SCREENS)
        self.assertIn("grid-template-rows:minmax(0,1fr) minmax(92px,auto) auto", SCREENS)
        self.assertIn(".sky-sensor-ribbon{grid-row:3;align-self:center;min-height:0}", SCREENS)
        self.assertIn(".sky-aircraft-empty,.sky-vista-caption,.sky-sensor-ribbon){color:#c3a9d4}", SCREENS)

    def test_combat_event_card_fits_above_kiosk_house_feed(self):
        self.assertIn("@media(min-width:1000px) and (min-height:701px) and (max-height:1000px) and (min-aspect-ratio:3/2)", SCREENS)
        self.assertIn(".kiosk-section:is([data-section=ufc],[data-section=pfl]) .kiosk-broadcast-layout{transform:scale(.88);transform-origin:center top}", SCREENS)

    def test_compact_sports_and_context_weather_include_authoritative_feels_like(self):
        self.assertIn("const compactWeatherLine = weather =>", INDEX)
        self.assertIn("Number.isFinite(apparent) ? ` · Feels ${Math.round(apparent)}°` : ''", INDEX)
        self.assertIn("sportsWeather.textContent = compactWeatherLine(lastWx)", INDEX)
        self.assertIn("$('context-weather').textContent = compactWeatherLine(lastWx)", INDEX)
        self.assertIn("white-space:normal;overflow-wrap:anywhere", SCREENS)

    def test_phone_dock_truncates_long_household_copy(self):
        brain = (ROOT / "output/brain.css").read_text()
        self.assertIn(".brain-dock-copy{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}", brain)
        self.assertIn(".brain-dock-people{display:none!important}", brain)

    def test_navigation_and_touch_contract(self):
        self.assertIn('class="kiosk-home-action"', MENU)
        self.assertIn("e.key === 'Escape'", MENU)
        self.assertIn("change('')", MENU)
        self.assertIn("min-height:48px", SCREENS)
        self.assertIn("Return to Home", MENU)

    def test_responsive_surface_and_cache_identity(self):
        self.assertIn(".kiosk-section.now-playing-surface", SCREENS)
        self.assertIn("@media(max-width:700px)", SCREENS)
        self.assertIn("@media(max-width:480px)", SCREENS)
        version = (ROOT / "VERSION").read_text().strip()
        self.assertIn(f"kiosk-menu.js?v={version}", INDEX)

    def test_non_phone_progress_is_directly_anchored_above_the_kiosk_dock(self):
        self.assertIn(
            "body.kiosk-now-playing .b-progress,body.kiosk-playback-active .b-progress{position:fixed!important",
            SCREENS,
        )
        self.assertIn(
            "inset:auto auto calc(var(--kiosk-lower-safe-area) + 8px) 6vw!important",
            SCREENS,
        )
        self.assertIn("z-index:9001", SCREENS)
        self.assertNotIn("body.kiosk-now-playing .stage,body.kiosk-playback-active .stage{bottom:", SCREENS)

    def test_progress_uses_reconciled_display_state_and_resets_outside_playback(self):
        source = (ROOT / "output/index.html").read_text()
        helper = (ROOT / "output/now-playing-progress.js").read_text()
        self.assertIn("MarqueeNowPlayingProgress.reconcile", source)
        self.assertIn("prior displayed/estimated offset", helper)
        self.assertIn("SOURCE_JITTER_TOLERANCE_MS = 2000", helper)
        self.assertIn("progressState = window.MarqueeNowPlayingProgress.reconcile(d, progressState", source)

    def test_browser_weather_facts_have_nonempty_fact_separators(self):
        self.assertIn("weather-fact-separator", SCREENS)
        self.assertIn("border-inline-start", SCREENS)
        self.assertIn("padding-inline-start", SCREENS)
        self.assertIn(".idle-weather-primary", SCREENS)
        self.assertIn(".idle-weather-secondary", SCREENS)
        self.assertIn("markWeatherFactSeparators", INDEX)

    def test_weather_fact_marking_skips_empty_facts_without_double_boundaries(self):
        self.assertIn("const present = Boolean(fact.textContent.trim())", INDEX)
        self.assertIn("present && seen", INDEX)
        self.assertIn("if (present) seen = true", INDEX)

    def test_cast_ambient_weather_facts_wrap_only_between_whole_facts(self):
        self.assertIn(
            "body.cast-display .idle-weather-primary,body.cast-display .idle-weather-secondary",
            SCREENS,
        )
        self.assertIn(
            "body.cast-display .idle-weather-primary>*,body.cast-display .idle-weather-secondary>*{white-space:nowrap}",
            SCREENS,
        )
        self.assertNotIn(
            "body.cast-display .idle-weather-primary>.weather-fact-separator",
            SCREENS,
        )

    def test_phone_playback_attaches_bounded_art_to_editorial_content(self):
        self.assertIn('grid-template-areas:"category poster" "identity poster" "meta poster" "plot poster" "progress poster" "device device"', SCREENS)
        self.assertIn("justify-self:end", SCREENS)
        self.assertIn("max-height:198px", SCREENS)
        self.assertIn("Check back when the next event is published.", MENU)
        self.assertNotIn("item.score", (ROOT / "output/attention-settings.js").read_text())

    def test_narrow_orbit_cannot_create_a_horizontal_scroller(self):
        self.assertIn("body.browser-controls{overflow-x:hidden}", SCREENS)
        self.assertIn("overflow-x:hidden;overflow-y:auto", SCREENS)
        self.assertIn("padding:clamp(88px,12vh,108px) 20px 88px", SCREENS)
        self.assertIn("body.kiosk-playback-active .stage{display:grid!important", SCREENS)
        # The responsive orbit is a background layer, so it remains ambient
        # without becoming scrollable content at any narrow width.
        self.assertIn("background-size:72vw 72vw,auto,auto,auto", SCREENS)
        self.assertIn("background-position:right -18% top 13%", SCREENS)
        self.assertIn("background-size:92vw 92vw,auto,auto,auto", SCREENS)
        self.assertIn("background-position:right -31% top 9%", SCREENS)


if __name__ == "__main__":
    unittest.main()
