"""Streamlit frontend for the same single-turn assistant as the CLI."""
from html import escape

import streamlit as st

from src.access import require_access

EXAMPLES = {
    "Black dress in M": "black dress size M",
    "Navy shirt under ₹1,500 · L": "navy shirt in L under 1500",
    "Return window": "How long can I return an item?",
    "Delivery fees": "Is delivery free?",
}
LABELS = {"openai": "GPT-4.1", "rules": "Rules only"}


def use_example(question):
    st.session_state.question = question
    st.session_state.run_example = True


def toggle_results():
    st.session_state.expanded = not st.session_state.expanded


def show_products(rows):
    from src.main import PREVIEW_SIZE, options

    total = len(rows)
    visible = rows if st.session_state.expanded else rows[:PREVIEW_SIZE]
    noun = "match" if total == 1 else "matches"
    st.caption(f"Showing {len(visible)} of {total} {noun}")
    # Render long lists in one block. All catalog text is literal.
    cards = []
    for row in visible:
        cards.append(f"""
        <article style="display:flex;justify-content:space-between;gap:1rem;
                        padding:1rem 0;border-top:1px solid #cad9d1">
            <div><strong>{escape(row['title'])}</strong><br>
                {escape(options(row))}<br>
                <small>{escape(row['product_id'])} / {escape(row['sku'])}</small></div>
            <div style="text-align:right;white-space:nowrap">
                <strong>₹{row['price']:,}</strong><br>{row['stock']} left</div>
        </article>""")
    st.html("".join(cards))
    if total > PREVIEW_SIZE:
        label = "Show Less" if st.session_state.expanded else f"Show More ({total - PREVIEW_SIZE})"
        st.button(label, on_click=toggle_results, width="stretch", key="expand")


def policy_reader():
    from src.help import INDEX, article_sections

    key = (st.query_params.get("article"), st.query_params.get("section"))
    source = INDEX.get(key)
    if source is None:
        st.warning("This section is not in the current help centre.")
        return
    st.title(source.title)
    st.caption(f"{source.article} · Version {source.version} · Cited section")
    for section in article_sections(source):
        if section != source:
            st.divider()
        st.subheader(section.heading)
        st.text(section.body)
    st.caption(f"Original URL · `{source.url}`")


def assistant():
    from src.main import MODES, answer

    state = st.session_state
    state.setdefault("question", state.get("last_question", st.query_params.get("q", "")[:400]))
    st.markdown("**NuShop**　 /　 Shopping assistant")
    st.title("What can I help you find?")
    mode = st.radio("Interpretation", MODES, index=MODES.index(state.get("last_mode", MODES[0])),
                    format_func=LABELS.get, horizontal=True,
                    label_visibility="collapsed")
    state.last_mode = mode
    with st.form("search", border=False):
        field, submit = st.columns([4, 1])
        field.text_input("Shop or ask about a policy", key="question", max_chars=400,
                         placeholder="Try cotton kurta in L", label_visibility="collapsed")
        submitted = submit.form_submit_button("Search", type="primary", width="stretch")
    st.caption("GPT-4.1 sends your question to OpenAI. Rules only uses the bundled data without a model call.")
    with st.container(horizontal=True, gap="small"):
        for label, question in EXAMPLES.items():
            st.button(label, on_click=use_example, args=(question,))

    # Only explicit searches run the assistant. Reruns reuse this session's answer.
    example = state.pop("run_example", False)
    if submitted or example:
        state.last_question = state.question
        with st.spinner("Checking NuShop…"):
            state.result = answer(state.question, mode)
        state.expanded = False
    if "result" in state:
        result = state.result
        st.divider()
        st.caption(f"Used {result.route}")
        st.text(result.message)
        if result.rows:
            show_products(result.rows)
        if result.source:
            s = result.source
            st.page_link(reader, label=s.citation(), icon=":material/menu_book:",
                         query_params={"article": s.article, "section": s.heading})
            st.caption(f"Original URL · `{s.url}`")


if __name__ == "__main__":
    st.set_page_config(page_title="NuShop · Shopping assistant", page_icon="🛍️")
    home = st.Page(assistant, title="Shopping assistant", default=True)
    reader = st.Page(policy_reader, title="Help centre", url_path="policy")
    page = st.navigation([home, reader], position="hidden")
    require_access()
    if page.url_path == reader.url_path:
        st.page_link(home, label="← Back to shopping assistant")
    page.run()
