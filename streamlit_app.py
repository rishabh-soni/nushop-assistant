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


def show_policy(source):
    from src.help import INDEX

    with st.expander(source.citation()):
        st.subheader(source.title)
        sections = [s for s in INDEX.values() if s.article == source.article]
        for section in sorted(sections, key=lambda s: s.heading != source.heading):
            st.markdown(f"**{section.heading}**")
            st.text(section.body)
    st.caption(f"Article URL · [{source.url}]({source.url})")


def main():
    st.set_page_config(page_title="NuShop · Shopping assistant", page_icon="🛍️")
    require_access()

    from src.main import MODES, answer

    state = st.session_state
    state.setdefault("question", st.query_params.get("q", "")[:400])
    st.markdown("**NuShop**　 /　 Shopping assistant")
    st.title("What can I help you find?")
    mode = st.radio("Interpretation", MODES, format_func=LABELS.get, horizontal=True,
                    label_visibility="collapsed")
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
            show_policy(result.source)


if __name__ == "__main__":
    main()
