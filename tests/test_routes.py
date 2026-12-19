class TestHtmlRoutes:
    async def test_index_page(self, client):
        response = await client.get("/")
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/html; charset=utf-8"
        assert "Nithin Dharavathu" in response.text
        assert "AI Engineer" in response.text or "Backend Developer" in response.text or "Freelancer" in response.text
        assert "Contact" in response.text
        assert "Projects" in response.text

    async def test_skills_page(self, client):
        response = await client.get("/skills")
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/html; charset=utf-8"
        assert "Skills" in response.text
        assert "Nithin Dharavathu" in response.text

    async def test_privacy_page(self, client):
        response = await client.get("/privacy")
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/html; charset=utf-8"
        assert "Privacy" in response.text or "privacy" in response.text.lower()

    async def test_terms_page(self, client):
        response = await client.get("/terms")
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/html; charset=utf-8"
        assert "Terms" in response.text or "terms" in response.text.lower()

    async def test_404_not_found(self, client):
        response = await client.get("/nonexistent-route")
        assert response.status_code == 404

    async def test_index_html_has_meta_tags(self, client):
        response = await client.get("/")
        assert 'name="description"' in response.text
        assert 'property="og:title"' in response.text
        assert 'name="twitter:card"' in response.text

    async def test_routes_return_different_content(self, client):
        index_resp = await client.get("/")
        skills_resp = await client.get("/skills")
        assert index_resp.text != skills_resp.text

    async def test_favicon_ico_route(self, client):
        response = await client.get("/favicon.ico")
        assert response.status_code == 200

    async def test_accessibility_skip_link_and_landmarks(self, client):
        index_resp = await client.get("/")
        assert 'class="skip-link"' in index_resp.text
        assert 'id="main-content"' in index_resp.text

        skills_resp = await client.get("/skills")
        assert 'id="main-content"' in skills_resp.text

    async def test_contact_form_feedback_element(self, client):
        response = await client.get("/")
        assert 'id="contact-form-feedback"' in response.text
        assert 'aria-live="polite"' in response.text

    async def test_robots_txt_route(self, client):
        response = await client.get("/robots.txt")
        assert response.status_code == 200
        assert "User-agent: *" in response.text
        assert "https://portfolio-website-phi-three-52.vercel.app/sitemap.xml" in response.text

    async def test_sitemap_xml_route(self, client):
        response = await client.get("/sitemap.xml")
        assert response.status_code == 200
        assert "urlset" in response.text
        assert "https://portfolio-website-phi-three-52.vercel.app/" in response.text

    async def test_seo_search_optimization_and_profiles(self, client):
        response = await client.get("/")
        assert response.status_code == 200
        text = response.text
        assert 'name="keywords"' in text
        assert 'name="author"' in text
        assert "Dharavathu Nithin" in text
        assert '"givenName": "Nithin"' in text
        assert '"familyName": "Dharavathu"' in text
        assert 'rel="canonical" href="https://portfolio-website-phi-three-52.vercel.app/"' in text
        assert "https://www.linkedin.com/in/nithin-dharavathu/" in text
        assert "https://github.com/Nithin-Dharavathu" in text
        assert "application/ld+json" in text
        assert '"@type": "Person"' in text
        assert '"@type": "ProfilePage"' in text
        assert '"sameAs"' in text
        assert 'rel="me noopener noreferrer"' in text

    async def test_chat_empty_message_returns_422(self, client):
        response = await client.post("/api/chat", json={"message": "   "})
        assert response.status_code == 422

    async def test_chat_streams_reply_bot_chunks(self, client, monkeypatch):
        from types import SimpleNamespace
        import main as app_main

        class FakeGraph:
            def stream(self, state, stream_mode="messages"):
                yield SimpleNamespace(content="ignored"), {"langgraph_node": "retrival_check"}
                yield SimpleNamespace(content="Hello "), {"langgraph_node": "reply_bot"}
                yield SimpleNamespace(content="from Nithin AI!"), {"langgraph_node": "reply_bot"}

        monkeypatch.setattr(app_main, "_get_chatbot_graph", lambda: FakeGraph())
        response = await client.post("/api/chat", json={"message": "What are Nithin's skills?"})
        assert response.status_code == 200
        assert "Hello " in response.text
        assert "from Nithin AI!" in response.text
        assert '"done": true' in response.text
