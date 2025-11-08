"""
Standalone script to generate OpenAPI spec without running the server.
Run this after activating your venv.
"""
import os
import sys
import json

# Add project root to path
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
sys.path.insert(0, project_root)

from calendar_api import app
from fastapi.openapi.utils import get_openapi

# Generate the OpenAPI schema
openapi_schema = get_openapi(
    title=app.title,
    version=app.version,
    description=app.description,
    routes=app.routes,
)

# Save to file in project root
output_path = os.path.join(project_root, "openapi.json")
with open(output_path, "w") as f:
    json.dump(openapi_schema, f, indent=2)

print("✅ OpenAPI spec saved to openapi.json")
print(f"📄 Full path: {output_path}")

