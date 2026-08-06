class TestOpenApiDocs:
    def test_root_endpoint(self, client):
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Z2 Notes API"
        assert data["docs"] == "/docs"

    def test_health_endpoint(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "timestamp" in data

    def test_ready_endpoint(self, client):
        response = client.get("/ready")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ready"
        assert data["database"] == "connected"

    def test_swagger_docs_accessible(self, client):
        response = client.get("/docs")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]

    def test_redoc_accessible(self, client):
        response = client.get("/redoc")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]

    def test_openapi_schema_generated(self, client):
        response = client.get("/openapi.json")
        assert response.status_code == 200
        schema = response.json()
        assert "openapi" in schema
        assert schema["info"]["title"] == "Z2 Notes API"
        paths = schema["paths"]
        assert "/auth/register" in paths
        assert "/auth/login" in paths
        assert "/notes/" in paths
        assert "/notes/{note_id}" in paths

    def test_openapi_schema_includes_note_create(self, client):
        response = client.get("/openapi.json")
        schema = response.json()
        register_post = schema["paths"]["/notes/"]["post"]
        assert "requestBody" in register_post

    def test_openapi_schema_includes_security_schemes(self, client):
        response = client.get("/openapi.json")
        schema = response.json()
        components = schema["components"]
        assert "securitySchemes" in components
        security_schemes = components["securitySchemes"]
        scheme = next(iter(security_schemes.values()))
        assert scheme["type"] == "http"
        assert scheme["scheme"] == "bearer"