"""Provider configuration scoped to a single Streamlit session."""

import re
import streamlit as st


def reset():
    for k in list(st.session_state):
        if k.startswith(
            (
                "personal_",
                "consent_",
                "model_cache_",
                "custom_id_",
                "selected_model_",
                "login_",
                "tested_",
                "added_",
            )
        ):
            del st.session_state[k]
    st.session_state["access_epoch"] = st.session_state.get("access_epoch", 0) + 1


def valid_model(value):
    return (
        bool(re.fullmatch(r"[@A-Za-z0-9][A-Za-z0-9_@./:-]{0,139}", value))
        and ".." not in value
        and "://" not in value
        and not value.startswith(("gsk_", "sk-", "cfat_", "cfut_"))
    )


def sidebar(secret, groq_models, cf_models, http_json, llm):
    S = st.session_state
    with st.sidebar:
        st.markdown(
            """<style>
        section[data-testid=stSidebar]{background:#f5f8fc;color:#11314d}
        .accesshead{padding:19px;border-radius:16px;color:white;background:radial-gradient(circle at 100% 0%,#097c99,transparent 64%),#092446;border:1px solid #195078}
        .accesshead small{color:#8ce9f5;letter-spacing:2px;font-weight:700}
        .accesshead strong{display:block;font-size:24px;color:white;margin:4px 0}
        .statusbar{border-radius:9px;padding:10px 14px;margin-bottom:4px;background:#e2f5f0;color:#075e51;font-weight:600}
        .statusbar.off{background:#fff2d8;color:#864704}
        </style><div class="accesshead"><small>NEXUSAI-X · V3.5</small><strong>AI workspace</strong>Connect a model or work locally.</div>""",
            unsafe_allow_html=True,
        )
        provider = st.selectbox(
            "AI provider",
            ["Groq", "Cloudflare Workers AI"],
            index=(
                0 if secret("GROQ_API_KEY") or not secret("CLOUDFLARE_API_TOKEN") else 1
            ),
        )
        groq = provider == "Groq"
        admin = secret("GROQ_API_KEY" if groq else "CLOUDFLARE_API_TOKEN") or ""
        account = "" if groq else secret("CLOUDFLARE_ACCOUNT_ID") or ""
        mode = st.radio(
            "Credentials",
            ["App administrator", "My credentials"],
            horizontal=True,
            key="source_mode",
        )
        personal = mode == "My credentials"
        if personal:
            st.caption(
                "Use a trusted deployment. The server receives your credentials for this session. Clear them before leaving a shared device."
            )
            with st.form("personal_form" + provider, clear_on_submit=True):
                user_account = (
                    ""
                    if groq
                    else st.text_input(
                        "Cloudflare account ID", type="password", key="login_id"
                    )
                )
                token = st.text_input(
                    "Groq API key" if groq else "Cloudflare Workers AI token",
                    type="password",
                    key="login_token" + provider,
                    autocomplete="off",
                )
                if st.form_submit_button("Use for this session"):
                    if (
                        not token.strip()
                        or re.search(r"\s", token.strip())
                        or (
                            not groq
                            and not re.fullmatch(
                                "[a-fA-F0-9]{32}", user_account.strip()
                            )
                        )
                    ):
                        st.error(
                            "Enter a valid token and, for Cloudflare, a 32-character hexadecimal account ID."
                        )
                    else:
                        S["personal_" + provider] = (
                            token.strip(),
                            user_account.strip(),
                        )
                        S["access_epoch"] = S.get("access_epoch", 0) + 1
            key, account = S.get("personal_" + provider, ("", ""))
        else:
            key = admin
        if any(k.startswith("personal_") for k in S):
            st.button("Clear personal credentials", on_click=reset)
        tag = provider + mode + str(S.get("access_epoch", 0))
        present = bool(key and (groq or re.fullmatch("[a-fA-F0-9]{32}", account)))
        if present:
            st.markdown(
                '<div class="statusbar">● &nbsp; Credentials loaded</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div class="statusbar off">○ &nbsp; Local tools available</div>',
                unsafe_allow_html=True,
            )
        if not present and not personal:
            st.caption("Choose My credentials to connect your own account.")
        cache = "model_cache_" + tag
        if groq and present and st.button("Refresh Groq models"):
            try:
                S[cache] = sorted(
                    {
                        m["id"]
                        for m in http_json(
                            "https://api.groq.com/openai/v1/models", key
                        )["data"]
                        if valid_model(m["id"])
                    }
                )
            except Exception:
                st.warning(
                    "Could not retrieve the model list. Check the key or enter a chat model ID."
                )
        base = groq_models if groq else cf_models
        live = S.get(cache, [])
        options = list(
            dict.fromkeys(
                [m for m in base if not live or m in live]
                + live
                + S.get("added_" + provider, [])
            )
        )
        model = st.selectbox(
            "Chat model", options + ["Add a model…"], key="selected_model_" + tag
        )
        if model == "Add a model…":
            value = st.text_input(
                "Model ID",
                key="custom_id_" + provider,
                placeholder="Provider model ID only",
            ).strip()
            model = value if valid_model(value) and value not in (key, account) else ""
            if value and not model:
                st.warning(
                    "Enter a provider model ID only. Do not enter a URL or token."
                )
            if st.button("Save model for this session", disabled=not model):
                if model not in options:
                    S.setdefault("added_" + provider, []).append(model)
                st.success("Model ID saved. It is active for this session.")
        ready = present and bool(model)
        cfg = dict(
            provider=provider,
            key=key,
            model=model,
            account=account,
            scope=tag,
            cooldowns=S.setdefault("api_cooldowns", {}),
        )
        st.caption(
            "Choose a chat-capable model available on your account. A connection test sends a short test prompt only."
        )
        if st.button("Test connection", disabled=not ready):
            try:
                llm(cfg, "Return OK.", "Connection test", 200)
                st.success("Model responded.")
            except Exception as exc:
                st.error(str(exc)[:250])
        st.divider()
        st.markdown("**Research privacy**")
        consent = st.checkbox(
            "Allow " + provider + " to process my task and selected research evidence",
            key="consent_" + tag,
            disabled=not ready,
        )
        st.caption(
            "Excerpts, datasets and review instructions may be sent for inference. Literature searches send queries to scholarly databases. Use only material you may share."
        )
        st.caption("Eight research agents · Separate plagiarism screening for reviews")
        return cfg, ready, bool(consent and ready)
