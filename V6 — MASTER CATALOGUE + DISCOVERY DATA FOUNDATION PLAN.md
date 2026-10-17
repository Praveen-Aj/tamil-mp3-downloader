V6 — MASTER CATALOGUE + DISCOVERY DATA FOUNDATION
=================================================

THIS IS A DATA / DISCOVERY / DOMAIN-CORRECTNESS PHASE.

The visual redesign is already ACCEPTED and FROZEN.

Do NOT redesign the UI again.
Do NOT introduce another visual theme.
Do NOT change the graphite/violet design system.
Do NOT change the current overall navigation structure.
Do NOT spend time on mobile-specific UX.

Desktop is the primary target:
1536 × 730

Mobile:
smoke-test only; it must not crash or become unusable.

============================================================
0. ABSOLUTE OPERATING RULES
============================================================

Repository:

    Praveen-Aj/tamil-mp3-downloader

Current branch:

    feature/v6-web-migration

NEVER modify:

    main

NEVER merge into main.

All work must remain on:

    feature/v6-web-migration

The existing V6 architecture is the implementation baseline.

The following are authoritative and must be preserved:

- Canonical SQLite library
- Canonical song identity / canonical hash logic
- LibraryService
- DownloadPlanner
- DownloadJobManager / ImportJobManager
- DownloadRegistry
- Provider Registry
- Provider adapters
- FTS5 search
- Filesystem reconciliation
- Download state machine
- Quality upgrade / no-downgrade logic
- Existing API/service boundaries
- React → REST/WebSocket → FastAPI → LibraryService → SQLite/filesystem architecture
- Existing audio playback
- Existing download workflow
- Existing URL import workflow

Discovery sources MUST NOT download directly.

The only valid download path remains:

Source
→ Discovery
→ Canonical matching
→ Download planning
→ Job manager
→ Filesystem

Do NOT create a second download pipeline.

============================================================
1. WHY THIS PHASE EXISTS
============================================================

The current V6 application has a serious data-foundation problem.

The UI currently exposes a catalogue of roughly 855 songs and 158 releases,
but the application was designed to be a much broader Tamil music discovery
and personal library manager.

Several current problems clearly indicate that the discovery/catalogue layer
has become too small, incomplete, or incorrectly classified:

1. Songs catalogue is only around 855 records.
2. Only a few songs are currently downloaded.
3. Top Charts contain tiny datasets such as:
   - 2020 → 2 songs
   - 2022 → 3 songs
   - 2023 → 1 song
4. Movies contains unrelated or incorrect images/data.
5. Example:
   "Arabic Kuthu" can end up associated with an unrelated/non-Tamil poster.
6. Movie sorting by release year exposes unrelated catalogue entities.
7. Compilation / playlist / album / chart data appears to be mixed into
   the movie/soundtrack domain.
8. We need a much richer catalogue so browsing itself is useful,
   even when most songs are not physically downloaded.
9. We must guarantee that expanding discovery does NOT create duplicate
   downloads or duplicate canonical song records.

The core conceptual requirement is:

CATALOGUE ≠ DOWNLOADED FILES

Example:

    Master catalogue:
        ~4,000+ songs

    Downloaded:
        3

    Not downloaded:
        catalogue total - 3

A user must be able to browse thousands of known songs and movies
without those items being physically downloaded.

============================================================
2. IMPORTANT REFERENCE DATA SOURCE
============================================================

We previously discussed and identified the following public reference dataset:

GitHub repository:

    https://github.com/sajeevan16/tamil-songs-corpus

Repository:

    sajeevan16/tamil-songs-corpus

README states that the corpus contains approximately:

    4,217 Tamil songs
    1,004 movies

The repository provides:

    tamil_songs_corpus.csv

and:

    tamil_songs_corpus_preprocessed_data.csv

The raw movie records contain fields including:

    movie
    year
    music
    actors
    movie_url
    movie_image
    movie_name_tamil
    movie_name_eng

and song-level fields including:

    song_title
    song_url
    song_music
    song_lyrics
    song_singers
    song_fulllyrics

This repository is extremely relevant to the current catalogue problem.

IMPORTANT:

Do NOT blindly import it.

Treat it as a REFERENCE / DISCOVERY DATASET.

The existing V6 canonical library remains authoritative for:

    canonical identity
    ownership
    physical files
    user metadata
    favorites
    playlists
    download history

The corpus is an external catalogue enrichment source.

============================================================
3. SECOND IMPORTANT REFERENCE:
   OUR OWN V5 IMPLEMENTATION AND HISTORY
============================================================

Before changing the current V6 data model, inspect the frozen V5 work.

Inspect:

    archive/v5-final/

and the V5 architecture/history documentation.

Also inspect relevant previous V5 commits / reports and determine:

1. How movies were discovered.
2. How songs were discovered.
3. How chart data was populated.
4. How canonical matching worked.
5. How duplicate prevention worked.
6. How artist/movie relationships were represented.
7. How artwork resolution worked.
8. Why previous V5 data was richer than the current V6 catalogue.
9. Whether useful V5 discovery/chart logic was lost during V6 migration.
10. Whether current V6 is incorrectly rebuilding some data from a smaller
    source.

Do NOT assume that missing V6 data should be recreated from scratch.

First determine what already exists in V5 and what can be reused.

============================================================
4. PHASE 0 — AUDIT ONLY
============================================================

THIS PHASE IS MANDATORY.

DO NOT MODIFY CODE.
DO NOT MODIFY DATABASE.
DO NOT IMPORT DATA.
DO NOT DELETE DATA.
DO NOT MIGRATE FILES.
DO NOT CHANGE UI.

Perform a read-only audit.

Inspect all relevant:

    frontend
    API
    FastAPI routers
    LibraryService
    database schema
    migrations
    canonicalizer
    planner
    providers
    movie discovery
    artwork resolution
    chart implementation
    song/movie/artist relationships
    tests
    V5 archive
    V6 implementation
    configuration

Also inspect the external Tamil Songs Corpus repository.

Produce a report covering:

A. Current V6 catalogue schema

B. Current V6 song counts

C. Current V6 movie/release counts

D. Current V6 artist counts

E. Current V6 chart counts / chart contents

F. Current entity types and whether they are clearly separated

G. Current song ↔ movie relationships

H. Current artwork resolution rules

I. Current source/provenance tracking

J. Current canonical identity algorithm

K. Current duplicate prevention behavior

L. Current ownership/download state model

M. Current physical filesystem behavior

N. V5 vs V6 data differences

O. Tamil Songs Corpus structure

P. Fields that can safely enrich V6

Q. Fields that cannot safely be trusted without validation

R. Missing metadata fields that should be introduced if needed

S. Why wrong movie posters and unrelated movie records are occurring

T. Why charts currently contain only tiny datasets

U. Whether current catalogue is being built from only a subset of discovery
   sources

============================================================
5. HARD GATE — STOP AFTER AUDIT
============================================================

After completing the audit:

STOP.

Do not implement anything.

Do not modify the database.

Do not import the 4,217 songs.

Do not change the UI.

Do not change artwork.

Do not change chart data.

Do not commit implementation code.

Return an audit report containing:

1. Current architecture
2. Current data model
3. Current problems
4. V5 capabilities that were lost or reduced
5. Tamil Songs Corpus analysis
6. Proposed target architecture
7. Proposed migration/import strategy
8. Proposed movie/entity classification rules
9. Proposed artwork validation rules
10. Proposed chart ingestion strategy
11. Proposed duplicate/canonical matching strategy
12. Proposed filesystem organization
13. Risks
14. Test strategy
15. Exact files that would need modification
16. Any schema migration required
17. Estimated impact on current 855-song catalogue
18. How the existing 3 owned/downloaded songs will remain untouched

Then STOP and WAIT for approval.

============================================================
6. TARGET ARCHITECTURE
============================================================

After approval, the final architecture must look conceptually like this:

                    EXTERNAL DISCOVERY SOURCES
                              |
              +---------------+----------------+
              |               |                |
              v               v                v
       Tamil Songs       Movie Sources      Chart Sources
          Corpus          /Providers        /Providers
              |               |                |
              +---------------+----------------+
                              |
                              v
                    NORMALIZATION / VALIDATION
                              |
                              v
                     CANONICAL DOMAIN MODEL
                              |
          +-------------------+-------------------+
          |                   |                   |
          v                   v                   v
        SONGS               MOVIES             ARTISTS
          |                   |                   |
          +-------------------+-------------------+
                              |
                              v
                    USER LIBRARY STATE
                              |
              +---------------+---------------+
              |               |               |
              v               v               v
          Downloaded     Not Downloaded   Upgrade Available
              |
              v
        Physical Files
              |
              v
C:\Users\Praveen\Downloads\Songs New

Charts are a separate domain and must link into canonical songs:

Chart Source
→ Chart Snapshot
→ Ranked Entries
→ Canonical Song Matching
→ Library State Overlay

============================================================
7. CATALOGUE VS FILESYSTEM — NON-NEGOTIABLE
============================================================

A catalogue entry must NOT imply a physical file exists.

For every canonical song, support:

    Catalog presence
    +
    Download state

Example:

    Song A
    Catalog: YES
    Downloaded: YES
    Quality: 320

    Song B
    Catalog: YES
    Downloaded: NO
    Target: 320

The UI must derive:

    All Tracks
    Downloaded
    Not Downloaded

dynamically from the database.

Never hardcode counts.

============================================================
8. IMPORT / ENRICHMENT STRATEGY
============================================================

Use the Tamil Songs Corpus to enrich the catalogue.

Approximately:

    ~4,217 source songs
    ~1,004 source movies

Do NOT simply insert 4,217 rows.

For every source record:

    source record
        ↓
    normalize metadata
        ↓
    determine entity type
        ↓
    canonical match
        ↓
    existing entity?
      /       \
    YES       NO
     |         |
    enrich    create canonical entity

Existing canonical songs must NOT be duplicated.

Existing owned songs must NOT be replaced.

Existing user metadata must NOT be overwritten.

Existing physical file paths must NOT be changed.

============================================================
9. CANONICAL SONG MATCHING
============================================================

The application already has canonical identity logic.

Inspect and reuse it.

Do NOT invent a completely separate identity system unless the audit proves
that the existing implementation is insufficient.

Potential matching dimensions may include:

    normalized title
    normalized artist
    normalized album/movie
    duration where trustworthy
    source identity
    alternate title forms

The result must be deterministic.

Example:

    Vaathi Coming
    Vaathi Coming - Master
    Vaathi Coming (From Master)
    Vaathi Coming from Spotify
    Vaathi Coming from chart source

may represent the same canonical song.

The system must determine this using existing canonicalization rules and
validated enrichment logic.

Do NOT merge songs merely because their titles are similar.

False merges are worse than separate records.

============================================================
10. DUPLICATE PREVENTION
============================================================

This is one of the most important requirements.

A song discovered from:

    Movie
    Chart
    Search
    Spotify
    YouTube
    Provider A
    Provider B
    Tamil Songs Corpus

must resolve to the existing canonical song whenever identity is proven.

Example:

    Master
      |
      +-- Vaathi Coming
      |
      +-- Vaathi Coming from Spotify
      |
      +-- Vaathi Coming from Chart

All should point to the same canonical song where appropriate.

There must never be category-specific physical duplication such as:

    Vaathi Coming.mp3
    Vaathi Coming (1).mp3
    Vaathi Coming - Chart.mp3

because the same song was discovered through multiple categories.

============================================================
11. MOVIE ENTITY MODEL
============================================================

This is a MAJOR issue and must be fixed at the domain/data level.

Clearly distinguish:

    MOVIE
    ALBUM
    PLAYLIST
    CHART
    SONG
    ARTIST

Do NOT treat all "collections" as movies.

Examples:

    "2023 Top Tamil Hits"      → CHART / COLLECTION
    Spotify playlist           → PLAYLIST
    music album                → ALBUM
    actual film                → MOVIE

A movie list must contain actual movie entities.

Do not show arbitrary playlists/charts/albums as movies.

============================================================
12. MOVIE METADATA VALIDATION
============================================================

A movie record should contain, where available:

    canonical_movie_id
    title
    Tamil title
    English title
    release year
    movie URL
    poster URL
    music director
    actors
    source/provenance

Every movie must preserve provenance.

Example:

    source = tamil_songs_corpus
    source_movie_url = ...
    source_movie_image = ...

Do not fabricate metadata.

Do not infer a release year merely because another field looks like a year.

If year is unknown:

    NULL / Unknown

is preferable to a false year.

============================================================
13. MOVIE POSTER / ARTWORK RULES
============================================================

The current application has incorrect artwork associations.

Example problem:

    Arabic Kuthu
    → unrelated / incorrect movie artwork

This must be fixed at the source/entity association level.

NEVER use an arbitrary search image just because it looks visually plausible.

Artwork hierarchy:

    Verified movie-specific artwork
          ↓
    trusted source artwork
          ↓
    validated provider artwork
          ↓
    no artwork / fallback

A correct "no poster available" state is better than a wrong poster.

For a movie poster to be accepted, it must correspond to that movie entity.

Do not derive poster identity from song title alone.

Do not use generic image search as an unconstrained fallback.

============================================================
14. SONG ↔ MOVIE RELATIONSHIPS
============================================================

Use explicit relationship data.

The design should support:

    songs
       ↕
    song_movies
       ↕
    movies

Do not depend on fragile assumptions such as:

    song.album == movie.title

or:

    "(From Movie)" in title

as the only relationship mechanism.

Those heuristics may be fallback enrichment methods, not authoritative
identity.

============================================================
15. CATALOGUE ARTWORK
============================================================

Artwork must be entity aware.

For SONG:

    1. embedded album/song artwork
    2. verified linked movie artwork
    3. verified album artwork
    4. verified artist artwork
    5. controlled fallback

For MOVIE:

    1. verified movie poster
    2. trusted source poster
    3. validated provider poster
    4. neutral fallback

For ARTIST:

    verified artist image
    then neutral fallback

Do not use unrelated images simply to avoid blank spaces.

============================================================
16. CHARTS — MAJOR FIX
============================================================

Current Top Charts data is not useful because some categories contain only
a handful of songs.

Examples currently observed:

    2020 → 2
    2022 → 3
    2023 → 1

This is NOT acceptable as the intended final chart experience.

Inspect the previous V5 implementation and determine why the richer chart
workflow existed there.

Earlier V5 work included real chart concepts such as:

    Tamil Top 100
    Apple Music / iTunes Tamil Top 100
    TamilMP3 Trending
    Evergreen Classics

and validated pagination of 100 tracks into five pages of 20.

Determine what happened to that functionality during V6.

Charts must NOT be generated simply by counting songs currently present
in the local catalogue.

Charts require actual chart source ingestion.

Target architecture:

    Chart Source
       ↓
    Chart Snapshot
       ↓
    Rank
    Title
    Artist
    Chart Date
    Source
       ↓
    Canonical Song Match
       ↓
    Library State Overlay

If a source provides 100 ranked songs:

    store the 100 entries

Do not reduce it to the handful of songs already present locally.

The chart UI should clearly distinguish:

    chart membership
    rank
    library state

Example:

    #1  Song A      Downloaded
    #2  Song B      Not Downloaded
    #3  Song C      Not Downloaded

The chart can therefore remain useful even with only 3 owned files.

============================================================
17. TOP CHARTS DATA QUALITY
============================================================

Every chart entry must retain:

    chart_id
    snapshot date
    rank
    source
    source URL where available
    canonical song ID

Do not hardcode chart entries.

Do not fabricate rankings.

Do not populate "Top Songs" using arbitrary database ordering.

Do not call a generic song listing a chart.

============================================================
18. SEARCH / DISCOVERY IMPROVEMENT
============================================================

The larger catalogue should become searchable.

Retain current SQLite FTS5 architecture.

Search should continue to cover:

    song title
    artist
    album/movie
    other validated metadata

Tamil Songs Corpus contains Tamil and English metadata and documents
synonym/stopword concepts.

Use those concepts only where compatible with the existing SQLite/FTS5
architecture.

Do NOT replace the existing FTS5 system with Solr.

Do NOT introduce an unnecessary new search engine.

============================================================
19. ARTIST DATA
============================================================

Artist classification must remain explicit.

Possible roles include:

    Singer
    Music Director / Composer
    Lyricist
    Actor
    Other

Do not expose arbitrary people as music artists just because their names
appear somewhere in metadata.

Do not hardcode individual names to hide incorrect data.

Classification must come from structured relationships / source fields /
validated role information.

============================================================
20. DOWNLOAD / DEDUPLICATION BEHAVIOR
============================================================

The expanded catalogue MUST NOT cause automatic downloading.

After catalogue expansion:

    Catalog expands
    ↓
    More "Not Downloaded" songs become visible
    ↓
    User decides what to download
    ↓
    DownloadPlanner handles acquisition

Example:

    Master
    20 canonical songs
    5 owned

UI:

    20 tracks
    5 Downloaded
    15 Not Downloaded

"Download Missing" must enqueue 15.

The 5 owned songs must be skipped.

No duplicates.

============================================================
21. QUALITY RULE
============================================================

Preserve:

    320 kbps target
    192 kbps target
    128 kbps target

The existing quality policy remains:

    higher quality may replace lower quality
    lower quality must NEVER replace higher quality

New catalogue ingestion must never alter the physical quality of existing
owned tracks.

Do not redownload existing 320 kbps files just because a new catalogue record
was imported.

============================================================
22. PHYSICAL DOWNLOAD ORGANIZATION
============================================================

The authoritative download directory is:

    C:\Users\Praveen\Downloads\Songs New

Do NOT change this path.

Do NOT move files during this catalogue phase.

Do NOT rename existing files during this catalogue phase.

Do NOT delete any physical audio files.

Do NOT automatically migrate existing files into a new folder structure.

However, DESIGN and DOCUMENT the intended final storage model.

The preferred conceptual organization is:

    Songs New\
        Movies\
            Movie Name\
                Track 01.mp3
                Track 02.mp3
                ...

        Standalone\
            Track.mp3

The exact structure must be finalized against the canonical data model.

Important:

One canonical song must never be copied once per category.

If a song appears in:

    Movie A
    Chart B
    Playlist C

it remains one canonical song.

Its classification/relationships live in SQLite.

Physical storage must remain deduplicated.

Do not implement filesystem reorganization in this phase unless explicitly
approved later.

============================================================
23. CURRENT OWNED FILES — PROTECTION
============================================================

The current owned files MUST remain untouched.

The current active library contains owned/downloaded audio that has already
been reconciled into:

    C:\Users\Praveen\Downloads\Songs New

Do not delete them.

Do not redownload them.

Do not downgrade them.

Do not replace them.

Do not change their paths unless a separately approved storage migration
phase is created.

============================================================
24. DATABASE MIGRATION SAFETY
============================================================

If schema changes are necessary:

1. Create a versioned migration.
2. Preserve existing records.
3. Preserve existing canonical IDs.
4. Preserve user metadata.
5. Preserve ownership state.
6. Preserve physical file paths.
7. Preserve existing source relationships where valid.
8. Make migration reversible where practical.
9. Back up the database before migration.
10. Validate row counts before and after.

Do NOT delete/rebuild the production database.

Do NOT reset the database.

Do NOT recreate canonical IDs unnecessarily.

============================================================
25. CURRENT DATABASE COUNTS — BASELINE
============================================================

Before implementation, record the current production DB values for:

    total songs
    songs by state
    owned songs
    movies
    artists
    charts
    playlists
    song-movie relationships
    song-artist relationships

Do not rely on screenshots.

Query the real production database.

Save the baseline to an audit report.

After import/enrichment, provide:

    BEFORE
    AFTER
    CREATED
    MERGED
    REJECTED
    UNCHANGED

for each entity category.

============================================================
26. DATA IMPORT RULES
============================================================

For every external source record, classify it as:

    ACCEPT
    MERGE
    REJECT
    NEEDS_REVIEW

Reasons must be recorded.

Examples:

    valid movie
    duplicate movie
    valid song
    duplicate song
    insufficient identity
    suspicious artwork
    conflicting year
    non-movie collection
    malformed metadata

Do not silently discard large numbers of records.

Provide counts and reasons.

============================================================
27. DATA PROVENANCE
============================================================

Every imported/enriched record should retain source provenance wherever the
schema supports it or can safely be extended.

At minimum, determine how to store:

    source/provider
    source entity ID or URL
    imported timestamp
    last refreshed timestamp

Do not make external data indistinguishable from user-owned metadata.

External metadata is refreshable.

User metadata is persistent.

============================================================
28. IMPORTANT: EXISTING DATA MUST WIN WHERE USER-OWNED
============================================================

The following are user/application state and must not be overwritten by
external catalogue enrichment:

    downloaded state
    local file path
    actual physical bitrate
    file size
    favorites
    ratings
    playlists
    user notes
    playback state / history where applicable

External metadata may enrich:

    movie poster
    source URL
    alternate title
    validated artist role
    discovery metadata

but only according to explicit conflict rules.

============================================================
29. VISUAL FREEZE
============================================================

The current visual system is ACCEPTED.

DO NOT redesign it.

Preserve:

    graphite background
    violet primary accent
    category accent colors
    current sidebar
    current header
    current player
    current Movies layout
    current Downloads layout
    current Songs layout
    current Settings structure
    compact quality chips
    current typography
    current spacing system

Small user-facing text/data corrections are allowed when required by the
data model.

Do NOT turn this phase into another visual redesign.

============================================================
30. SETTINGS
============================================================

Keep:

    Preferred Download Quality

Use clear terminology.

The helper text should communicate:

    New downloads prefer this quality when available.
    Existing higher-quality files are never downgraded.

Advanced Diagnostics:

    HIDDEN from normal user-facing Settings.

Do NOT remove the backend diagnostic APIs.

Do NOT expose developer/debug controls unless explicitly required.

============================================================
31. LAUNCHER
============================================================

The application must continue to behave as a local desktop application.

Existing desktop launcher:

    launch_app.bat

must remain the normal entry point.

Desired behavior:

    Double-click shortcut
        ↓
    silent background server
        ↓
    browser opens
        ↓
    http://127.0.0.1:8765

No visible command prompt.

If the server is already running:

    do not start a second instance
    open the browser instead

Do not redesign the launcher unnecessarily.

============================================================
32. LOCAL DESKTOP SCOPE
============================================================

This is a desktop-first local application.

Target:

    1536 × 730

Secondary desktop validation:

    1366 × 768

Mobile:

    smoke test only

Do NOT spend implementation effort on hosting this remotely.

Do NOT add cloud deployment.

Do NOT add LAN/mobile architecture.

============================================================
33. VALIDATION SCENARIOS
============================================================

After implementation is approved, validate the following real cases.

--------------------------------------------
A. CATALOGUE EXPANSION
--------------------------------------------

Verify the imported source produces a substantially richer catalogue.

Report:

    source records
    accepted records
    merged records
    rejected records
    review records

--------------------------------------------
B. CANONICAL DEDUPLICATION
--------------------------------------------

Test known repeated songs across sources.

Example:

    Movie
    Chart
    Search
    Spotify

Verify one canonical song.

--------------------------------------------
C. MOVIE CLASSIFICATION
--------------------------------------------

Verify that:

    Movie
    Album
    Playlist
    Chart

are not confused.

--------------------------------------------
D. MOVIE ARTWORK
--------------------------------------------

Spot check known examples.

Example:

    Arabic Kuthu → Beast

Artwork must correspond to the actual movie.

Also test several other known Tamil songs/movies.

--------------------------------------------
E. YEAR
--------------------------------------------

Sort Movies by:

    Release Year ASC
    Release Year DESC

Verify the ordering uses movie release year and not another entity's year.

Unknown year must not be guessed.

--------------------------------------------
F. CHARTS
--------------------------------------------

Verify that a real chart source provides a meaningful number of entries.

If source contains 100 tracks:

    100 entries must be represented

Validate pagination.

Validate ranking.

Validate canonical linkage.

Validate Downloaded / Not Downloaded overlay.

--------------------------------------------
G. DOWNLOAD MISSING
--------------------------------------------

Pick a movie with multiple songs.

Verify:

    total catalogue tracks
    owned tracks
    missing tracks

and confirm:

    Download Missing = only missing songs

--------------------------------------------
H. DUPLICATE DOWNLOAD PROTECTION
--------------------------------------------

Download/discovery repeated through two different sources.

Verify:

    one canonical song
    one physical file

--------------------------------------------
I. QUALITY
--------------------------------------------

Verify:

    downloaded 320 remains 320
    lower-quality source does not replace it
    missing track shows target quality
    actual file quality remains authoritative

--------------------------------------------
J. RESTART
--------------------------------------------

Restart application.

Verify:

    catalogue persists
    ownership persists
    file paths persist
    favourites persist
    playlists persist

--------------------------------------------
K. SEARCH
--------------------------------------------

Search newly imported songs and movies.

Verify FTS5 indexes are updated.

============================================================
34. TESTS
============================================================

Run the relevant existing tests before changes.

Then run after changes:

    npm run build

    pytest tests/unit/

    pytest tests/web_api/

    pytest tests/ -k "e2e or browser"

Also create targeted regression tests for:

    catalogue import
    canonical deduplication
    movie classification
    movie artwork validation
    chart ingestion
    chart pagination
    downloaded/not-downloaded counts
    provenance
    restart persistence

Do not weaken existing tests merely to make them pass.

Do not replace real behavior with mocks except where mocks are explicitly
appropriate for deterministic unit tests.

============================================================
35. DATABASE / FILESYSTEM RECONCILIATION
============================================================

At the end of the data phase verify:

    DB-owned files
        =
    physical files recognized by the application

For every owned song:

    DB state
    file path
    file existence
    codec
    actual bitrate
    size

must agree.

Do NOT perform destructive cleanup automatically.

Any orphan found must be reported first.

============================================================
36. SCREENSHOT VALIDATION
============================================================

After implementation, capture desktop screenshots only for affected areas.

Minimum:

    Songs
    Movies
    Movie Detail
    Charts
    Downloads
    Settings

Viewport:

    1536 × 730

Also verify:

    Downloads ACTION column
    Retry buttons
    quality chips
    catalogue counts
    movie posters
    chart item counts

Do not perform another broad UI redesign.

============================================================
37. REPORTING REQUIREMENTS
============================================================

Produce a final implementation report containing:

GIT
----

    Branch
    Commit SHA
    Final HEAD
    Working tree status

CATALOGUE
---------

    Before songs
    After songs
    Songs added
    Songs merged
    Songs rejected

MOVIES
------

    Before movies
    After movies
    Movies added
    Movies merged
    Invalid/non-movie records rejected

ARTISTS
-------

    Before
    After
    Changes by role

CHARTS
------

    Chart sources
    Chart snapshots
    Entries imported
    Entries canonicalized
    Pagination validation

DEDUPLICATION
-------------

    Duplicate source records found
    Canonical merges
    Duplicate physical files prevented

ARTWORK
--------

    Movies with verified artwork
    Movies without artwork
    Incorrect/suspicious artwork rejected

OWNERSHIP
---------

    Existing owned tracks preserved
    Existing physical files preserved
    Download count before
    Download count after

FILESYSTEM
----------

    Authoritative directory
    Number of files
    Any orphaned files
    Any broken DB references

TESTS
-----

    npm run build
    pytest tests/unit/
    pytest tests/web_api/
    pytest tests/ -k "e2e or browser"
    new regression tests

SCREENSHOTS
-----------

    filenames
    viewport
    validation result

============================================================
38. SAFETY / PRESERVATION
============================================================

NEVER delete:

    C:\Users\Praveen\Downloads\Songs New\

NEVER delete existing owned MP3 files.

NEVER delete or modify:

    archive/v5-final/
    backup/v5_final_full_project_backup.zip
    data/audit_v5_6/

NEVER modify main.

NEVER merge main.

NEVER reset the production database.

NEVER perform destructive filesystem cleanup during this phase.

NEVER blindly import external metadata.

NEVER fabricate movie posters.

NEVER fabricate chart rankings.

NEVER create duplicate canonical songs to satisfy a UI count.

NEVER hardcode catalogue counts.

============================================================
39. IMPLEMENTATION PRIORITY
============================================================

Priority order:

1. Understand current V6 data model.
2. Compare current V6 against V5.
3. Inspect Tamil Songs Corpus.
4. Establish safe catalogue enrichment architecture.
5. Fix entity classification.
6. Fix movie relationships.
7. Fix artwork provenance/validation.
8. Restore meaningful chart ingestion.
9. Preserve canonical deduplication.
10. Preserve ownership/download state.
11. Validate filesystem/download invariants.
12. Only then make minimal UI data corrections.

Do NOT start with UI changes.

============================================================
40. SUCCESS CRITERIA
============================================================

The phase is successful only when all of the following are true:

[ ] Catalogue is substantially richer than the current 855-song dataset.

[ ] External records are normalized into the existing canonical model.

[ ] Existing canonical songs are reused instead of duplicated.

[ ] Existing downloaded songs remain downloaded.

[ ] Existing physical files remain untouched.

[ ] Download Missing correctly calculates only missing songs.

[ ] Movie, album, playlist and chart entities are clearly separated.

[ ] Movie ↔ song relationships are explicit and reliable.

[ ] Movie release years are from movie metadata and are not guessed.

[ ] Movie posters correspond to the actual movie entity.

[ ] Incorrect/suspicious artwork is rejected rather than substituted
    with unrelated images.

[ ] Top Charts contain meaningful real chart data instead of tiny
    database-derived subsets.

[ ] Chart rankings are source-derived, not fabricated.

[ ] Chart entries link to canonical songs.

[ ] Chart UI shows library ownership independently from chart membership.

[ ] Search works against the enriched catalogue.

[ ] Duplicate discovery does not create duplicate physical downloads.

[ ] Quality upgrade / no-downgrade rules remain intact.

[ ] Authoritative path remains:

    C:\Users\Praveen\Downloads\Songs New

[ ] Launcher remains silent and opens:

    http://127.0.0.1:8765

[ ] Advanced Diagnostics remains hidden from normal Settings.

[ ] Visual redesign remains frozen.

[ ] Desktop remains the primary UX target.

[ ] Mobile receives only a smoke test.

============================================================
41. FINAL EXECUTION RULE
============================================================

PHASE 0:

    AUDIT ONLY
    NO CHANGES
    REPORT
    STOP

After explicit approval:

    IMPLEMENT
    MIGRATE/ENRICH SAFELY
    TEST
    VERIFY DATABASE
    VERIFY FILESYSTEM
    VERIFY REAL BROWSER
    CAPTURE SCREENSHOTS
    COMMIT
    PUSH

Final commit should use a focused message such as:

    feat(v6): establish enriched master catalogue and discovery integrity

Do not combine this work with an unrelated visual redesign.

At the end, report exact commit SHA and exact before/after data counts.

STOP.