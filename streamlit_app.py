"""News 60 • Streamlit entry point."""
from datetime import datetime
from hashlib import sha256
from math import ceil
from urllib.parse import urlsplit

import streamlit as st
import web_auth

import captions
import engine
import matchday
import soundtrack
import sources
import web_studio as studio

st.set_page_config(page_title="News 60 | Newsroom & reel studio",
                   page_icon=":material/newspaper:", layout="wide")
email = web_auth.require_access()
state = st.session_state
FEED, EDIT, EXPORT = "Headlines", "Editor", "Export"
for key, initial in dict(stories=[], reports=[], step=FEED, offset=0, downloads={},
                         active=None, bundle=None, sample=None).items():
    state.setdefault(key, initial)
stories = state.stories
now = datetime.now(studio.IST)


@st.cache_data(ttl=300, max_entries=4, show_spinner=False)
def headlines(rolling, day):
    # The date in the cache key invalidates yesterday's edition at midnight IST.
    rows, missing = sources.fetch(rolling, studio.IST)
    return rows, missing, datetime.now(studio.IST).strftime("%H:%M")


def navigate(step):
    state.step = step


def add(item):
    if len(stories) < studio.MAX_STORIES:
        stories.append(item)
        state.active = item.uid


def remove(item):
    stories.remove(item)
    if state.active == item.uid:
        state.active = stories[0].uid if stories else None
    if not stories:
        navigate(FEED)


def move(index, delta):
    stories.insert(index + delta, stories.pop(index))


def reset_page():
    state.offset = 0


def refresh():
    reset_page()
    headlines.clear()


def select_page(delta):
    state.offset += delta


def store_field(item, field, key):
    if field == "draft":
        item.draft = state[key]
    else:
        item.row[field] = state[key]


def use_draft(item, text):
    item.draft = text
    state["draft_" + item.uid] = text


def upload_box(key):
    return st.file_uploader("Photo (optional)", type=["jpg", "jpeg", "png", "webp"],
                            key=key, max_upload_size=10)


@st.dialog("Write a story", icon=":material/edit_note:")
def custom():
    web_auth.require_access()
    with st.form("custom_news"):
        title = st.text_input("Headline", max_chars=225, key="custom_title")
        section = st.pills("Section", ["Cricket", "Sport", "India", "World"],
                           default="Cricket", required=True, key="custom_section")
        draft = st.text_area("Draft", placeholder="Use a new line for each caption.",
                             height=145, max_chars=2200, key="custom_draft")
        photo = upload_box("custom_upload")
        if st.form_submit_button("Add to editor", type="primary", width="stretch", key="add_custom"):
            try:
                item = studio.custom_story(title, section, draft)
                if photo:
                    item.add_photo(photo)
                add(item)
                state.open_editor = True
                st.rerun()
            except ValueError as err:
                st.error(str(err))


@st.dialog("Build roundup drafts", icon=":material/article:")
def build_drafts():
    web_auth.require_access()
    reports = [s for s in stories if not s.row.get("custom")]
    st.write("Replace the drafts for selected news reports with article excerpts sized for a shared minute? Custom stories stay as written.")
    if st.button("Replace report drafts", type="primary", key="replace_drafts"):
        with st.spinner("Reading selected reports…"):
            drafts = sources.drafts([s.row for s in reports])
            for item, draft in zip(reports, drafts):
                use_draft(item, draft)
        st.rerun()


def card(row):
    link = row["link"]
    key = sha256(link.encode()).hexdigest()[:16]
    selected = next((s for s in stories if s.row["link"] == link), None)
    with st.container(border=True, height="stretch", gap="small"):
        with st.container(horizontal=True, vertical_alignment="center"):
            section = row["section"]
            st.badge(section, color="orange" if section == "India" else "primary" if section == "Cricket"
                     else "blue" if section == "World" else "violet")
            stamp = datetime.fromisoformat(row["date"])
            st.caption(f"{row['source']}  ·  {stamp:%d %b, %H:%M}")
        image = next((url for url in row["photos"] if url.startswith("https://")
                      and urlsplit(url).hostname in matchday.hosts), None)
        if image:
            st.image(image, alt=f"Publisher photo for {row['title']}", width="stretch")
        st.subheader(row["title"], anchor=False)
        if not image and row["summary"]:
            st.text(short(row["summary"], 150))
        st.space("stretch")
        with st.container(horizontal=True):
            if selected:
                st.button("Selected", icon=":material/check_circle:", key="remove_" + key,
                          type="primary", on_click=remove, args=(selected,), help="Remove from editor")
            else:
                st.button("Add story", icon=":material/add:", key="add_" + key,
                          on_click=add, args=(studio.Story(dict(row), row["summary"]),),
                          disabled=len(stories) >= studio.MAX_STORIES)
            st.link_button("Read", link, icon=":material/open_in_new:", type="tertiary")


def short(text, length=55):
    return text if len(text) <= length else text[:length].rsplit(" ", 1)[0] + "…"


def change_photo(item, index, cover=False):
    if index in item.picks:
        item.picks.remove(index)
    elif not cover:
        item.picks.append(index)
    if cover:
        item.picks.insert(0, index)


def delete_photo(item, index):
    item.photos.pop(index)
    item.picks = [i - int(i > index) for i in item.picks if i != index]


def manage_photos(item):
    st.subheader("Photos", anchor=False)
    st.caption("The cover goes on your post and story. Selected photos rotate through the reel. Leave all unselected for a graphic background.")
    if not item.row.get("custom"):
        if st.button("Find related photos", icon=":material/image_search:", key="find_" + item.uid,
                     disabled=len(item.photos) >= 6):
            with st.spinner("Searching the article, related reports and public social feeds…"):
                try:
                    choices = matchday.gallery(item.row, state.reports, True)
                    seen = {url for _, url, _ in item.photos}
                    new = [p for p in choices if p[1] not in seen]
                    if not new:
                        st.info("No more matching photos. You can upload your own below.")
                    item.photos.extend(new[:6-len(item.photos)])
                except Exception:
                    st.warning("The photo search is unavailable. Try an upload instead.")
    if item.photos:
        st.caption("Check the subject and usage rights before choosing a photo.")
        gallery = st.grid(3, min_column_width=190)
        for index, (image, _, report) in enumerate(item.photos):
            photo_key = f"{item.uid}_{index}"
            picked = index in item.picks
            cover = item.picks[:1] == [index]
            with gallery.cell():
                st.image(image, width="stretch", alt=f"Photo {index+1} from {report['source']} for {item.row['title']}")
                st.caption(report["source"])
                with st.container(horizontal=True, gap="xsmall"):
                    st.button("Cover" if cover else "Use as cover", disabled=cover,
                              key="cover_" + photo_key, on_click=change_photo, args=(item, index, True),
                              type="primary" if cover else "secondary")
                    st.button("Deselect" if picked else "Include", key="pick_" + photo_key,
                              on_click=change_photo, args=(item, index))
                    st.button("", icon=":material/delete:", key="delete_" + photo_key,
                              help="Remove photo", on_click=delete_photo, args=(item, index))
    if len(item.photos) < 6:
        with st.form("upload_" + item.uid, clear_on_submit=True, border=False):
            photo = upload_box("photo_" + item.uid)
            if st.form_submit_button("Add as cover", icon=":material/upload:"):
                if photo:
                    try:
                        item.add_photo(photo)
                        st.rerun()
                    except ValueError as err:
                        st.error(str(err))
                else:
                    st.warning("Choose a photo to upload first.")
    else:
        st.caption("Remove a photo to make room for another.")


def choose_story(uid):
    state.active = uid


def show_media_controls():
    mode = st.segmented_control("Sound", ["Music", "Voiceover"], default="Music", required=True,
                                key="mode", persist_state="session")
    if mode == "Music":
        sound = st.selectbox("Soundtrack", list(soundtrack.TRACKS), key="track", persist_state="session")
        bpm, mood = soundtrack.TRACKS[sound]
        st.caption(f"{bpm} BPM · {mood}")
    else:
        sound = st.selectbox("Presenter", [*engine.INDIA, *engine.sarvam.VOICES], key="voice",
                             persist_state="session")
        provider = "Sarvam AI" if sound in engine.sarvam.VOICES else "Microsoft"
        st.caption(f"{provider} receives your script when you create a narrated reel.")
    animation = st.selectbox("Text animation", captions.STYLES, index=captions.STYLES.index(captions.DEFAULT),
                             key="animation", persist_state="session")
    demo = sound in engine.sarvam.VOICES and not engine.sarvam.configured()
    if demo:
        st.info("Sarvam narration needs a server API key. Some voices have a public sample.")
    if st.button("Preview audio", icon=":material/play_arrow:", key="preview",
                 disabled=demo and engine.sarvam.VOICES[sound] not in engine.sarvam.SAMPLES):
        with st.spinner("Loading preview…"):
            try:
                state.sample = (sound, studio.preview(sound))
            except Exception:
                st.error("Audio preview unavailable. Check the voice service or try another option.")
    if state.sample and state.sample[0] == sound:
        st.audio(state.sample[1], alt=f"Preview of {sound}")
        if mode == "Voiceover" and not demo:
            st.caption(studio.sample_text(sound))
    return sound, animation, demo


if state.pop("open_editor", False):
    navigate(EDIT)
with st.container(horizontal=True, vertical_alignment="center", gap="medium"):
    st.title("News :primary[60]", anchor=False, width="content")
    st.space("stretch")
    web_auth.account_menu(email)
    st.segmented_control("Workspace", [FEED, EDIT, EXPORT], key="step",
                         required=True, label_visibility="collapsed")
    if st.button("Custom news", type="primary", icon=":material/add:", key="custom",
                 disabled=len(stories) >= studio.MAX_STORIES):
        custom()

if state.step == FEED:
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        scope = st.pills("Desk", ["All news", "Cricket only", "All sports", "Other sports", "India", "World"],
                         default="All news", required=True, key="scope", persist_state="session",
                         on_change=reset_page, label_visibility="collapsed")
        st.space("stretch")
        period = st.segmented_control("Period", ["Today", "Last 24 hours"], required=True, default="Today",
                                      key="period", persist_state="session", on_change=reset_page,
                                      label_visibility="collapsed")
    with st.container(horizontal=True, vertical_alignment="center"):
        search = st.text_input("Search headlines", type="search", placeholder="Team, topic or publisher",
                               key="search", persist_state="session", width=265, on_change=reset_page,
                               label_visibility="collapsed")
        st.button("Refresh", icon=":material/refresh:", on_click=refresh, key="refresh", type="tertiary")
        st.space("stretch")
        st.button(f"Edit selection ({len(stories)}/{studio.MAX_STORIES})", icon=":material/arrow_forward:",
                  icon_position="right", type="primary", disabled=not stories, key="edit",
                  on_click=navigate, args=(EDIT,))
    status = st.empty()
    with st.skeleton(height=300):
        reports, missing, updated = headlines(period != "Today", now.date())
        state.reports = reports
        results = [r for r in reports if sources.visible(r["section"], scope)
                   and search.casefold().strip() in (r["title"] + " " + r["source"]).casefold()]
        pages = max(1, ceil(len(results) / 6))
        state.offset = min(state.offset, pages - 1)
        priority = "Cricket first  ·  " if scope in ("All news", "All sports") else ""
        status.caption(f"{now:%A, %d %B}  ·  {len(results)} headlines  ·  {priority}Updated {updated} IST")
        if not reports:
            st.info("No reports available. Try the last 24 hours, refresh, or add custom news.")
        elif not results:
            st.info("No matches. Try another desk or search term.")
        if missing:
            with st.expander(f"{len(missing)} feeds unavailable"):
                st.text(", ".join(missing))
        start = state.offset * 6
        with st.grid(3, min_column_width=295, gap="medium"):
            for report in results[start:start+6]:
                card(report)
        if pages > 1:
            with st.container(horizontal=True, horizontal_alignment="center", vertical_alignment="center"):
                st.button("Previous", icon=":material/chevron_left:", key="previous", disabled=not start,
                          on_click=select_page, args=(-1,))
                st.caption(f"{state.offset+1} / {pages}")
                st.button("Next", icon=":material/chevron_right:", key="next", disabled=state.offset+1 >= pages,
                          on_click=select_page, args=(1,))
elif state.step == EDIT and stories:
    with st.container(horizontal=True, vertical_alignment="center"):
        st.header("Story editor", anchor=False, width="content")
        st.space("stretch")
        st.button("Choose formats", icon=":material/arrow_forward:", icon_position="right", key="to_export",
                  on_click=navigate, args=(EXPORT,), type="primary")
    queue, editor = st.columns([1, 2], gap="large")
    with queue:
        st.subheader(f"Running order · {len(stories)}", anchor=False)
        for pos, item in enumerate(stories):
            with st.container(border=True):
                st.button(f"{pos+1:02}   {short(item.row['title']) or 'Untitled'}", width="stretch",
                          type="primary" if item.uid == state.active else "tertiary",
                          key="open_" + item.uid, on_click=choose_story, args=(item.uid,))
                with st.container(horizontal=True, vertical_alignment="center"):
                    st.button("", icon=":material/arrow_upward:", key="up_" + item.uid, disabled=pos == 0,
                              help="Move earlier", on_click=move, args=(pos, -1))
                    st.button("", icon=":material/arrow_downward:", key="down_" + item.uid,
                              disabled=pos == len(stories)-1, help="Move later", on_click=move, args=(pos, 1))
                    st.button("Remove", type="tertiary", key="drop_" + item.uid,
                              on_click=remove, args=(item,))
        if sum(not s.row.get("custom") for s in stories) > 1:
            if st.button("Build roundup drafts", icon=":material/article:", key="build"):
                build_drafts()
        st.button("More headlines", icon=":material/add:", on_click=navigate, args=(FEED,), key="more")
    with editor:
        current = next(s for s in stories if s.uid == state.active)
        uid = current.uid
        st.badge(current.row["source"], color="primary")
        st.text_input("Headline", current.row["title"], max_chars=225, key="title_" + uid,
                      on_change=store_field, args=(current, "title", "title_" + uid))
        if not current.row.get("custom"):
            if st.button("Replace draft from article", key="auto_" + uid, icon=":material/article:"):
                with st.spinner("Reading the article…"):
                    use_draft(current, sources.drafts([current.row])[0])
        state.setdefault("draft_" + uid, current.draft)
        st.text_area("Draft", height=190, max_chars=2200, key="draft_" + uid,
                     on_change=store_field, args=(current, "draft", "draft_" + uid))
        with st.container(horizontal=True, vertical_alignment="center"):
            st.caption(f"{len(current.draft.split())} words · One line per caption, or use a paragraph for automatic breaks.")
            st.button("Split into lines", on_click=use_draft,
                      args=(current, "\n".join(captions.captions(current.draft))), key="split_" + uid)
        st.caption("Drafts up to 32 words also appear on posts and stories when space allows.")
        st.divider()
        manage_photos(current)
elif state.step == EXPORT and stories:
    st.header("Prepare your export", anchor=False)
    settings, review = st.columns([1, 1.35], gap="large")
    with settings:
        formats = st.pills("Formats", list(studio.FORMATS), selection_mode="multi",
                           default=["Post", "Story", "60s reel"], key="formats", persist_state="session")
        st.caption("One 4:5 post and one 9:16 story per headline. One vertical reel for the whole selection.")
        sound, animation, blocked = soundtrack.DEFAULT, captions.DEFAULT, False
        if "60s reel" in formats:
            sound, animation, blocked = show_media_controls()
    with review:
        with st.container(border=True):
            st.subheader("Final review", anchor=False)
            for pos, item in enumerate(stories, 1):
                st.text(f"{pos:02}   {item.row['title']}")
                st.caption(f"{len(item.draft.split())} words · " +
                           (f"{len(item.picks)} selected photos" if item.picks else "Graphic background"))
                if not item.row["title"].strip():
                    blocked = True
                    st.warning("Every story needs a headline.")
            if "60s reel" in formats:
                try:
                    parts = studio.script(stories, sound)
                    with st.expander(f"Preview captions · {len(parts)} screens"):
                        for n, (_, line) in enumerate(parts, 1):
                            st.text(f"{n:02}   {line}")
                except ValueError as err:
                    st.warning(str(err))
                    blocked = True
            with st.container(horizontal=True):
                st.button("Back to editor", key="back", on_click=navigate, args=(EDIT,))
                create = st.button("Create files", type="primary", icon=":material/movie_creation:",
                                   disabled=blocked or not formats, key="create")
            if create:
                progress = st.empty()
                try:
                    with st.spinner("Creating files…", show_time=True):
                        files = studio.create_files(stories, formats, sound, animation, progress.caption)
                        state.downloads = files
                        state.bundle = studio.archive(files) if len(files) > 1 else None
                    st.success("Your files are ready below.")
                except ValueError as err:
                    st.error(str(err))
                except Exception:
                    st.error("Export failed. Check your audio service and server resources, then try again.")
                finally:
                    progress.empty()
else:
    st.header("Start your selection", anchor=False)
    st.caption("Choose up to six headlines or write your own with Custom news.")
    st.button("Browse headlines", on_click=navigate, args=(FEED,), type="primary")

if state.step == EXPORT and state.downloads:
    st.subheader("Last successful export", anchor=False)
    st.caption("Changes in the editor apply to your next export. Download these files before closing or reloading the tab.")
    with st.container(horizontal=True):
        if state.bundle:
            st.download_button("Download all", state.bundle, "news60.zip", "application/zip",
                               type="primary", icon=":material/download:", on_click="ignore")
        for filename, data in state.downloads.items():
            mime = "video/mp4" if filename.endswith(".mp4") else "image/png"
            st.download_button(filename, data, filename, mime, icon=":material/download:", on_click="ignore")
