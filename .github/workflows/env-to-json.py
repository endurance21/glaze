#!/usr/bin/env python3
"""Convert .env file to JSON format for Azure Web App."""
import json
import os
import sys
from pathlib import Path

def env_to_json(env_file_path: str, output_file: str = None) -> dict:
    """Convert .env file to JSON dictionary."""
    env_path = Path(env_file_path)
    
    if not env_path.exists():
        print(f"❌ Error: {env_file_path} not found", file=sys.stderr)
        sys.exit(1)
    
    env_vars = {}
    
    with open(env_path, 'r') as f:
        for line in f:
            line = line.strip()
            
            # Skip empty lines and comments
            if not line or line.startswith('#'):
                continue
            
            # Parse KEY=VALUE
            if '=' in line:
                key, value = line.split('=', 1)
                key = key.strip()
                value = value.strip()
                
                # Remove quotes if present
                if value.startswith('"') and value.endswith('"'):
                    value = value[1:-1]
                elif value.startswith("'") and value.endswith("'"):
                    value = value[1:-1]
                
                # Skip empty values
                if value:
                    env_vars[key] = value
    
    # Write to JSON file if output specified
    if output_file:
        with open(output_file, 'w') as f:
            json.dump(env_vars, f, indent=2)
        print(f"✅ Converted {env_file_path} to {output_file}")
    
    return env_vars

if __name__ == "__main__":
    # Default to backend/.env
    env_file = sys.argv[1] if len(sys.argv) > 1 else "backend/.env"
    output_file = sys.argv[2] if len(sys.argv) > 2 else ".github/workflows/azure-env-from-local.json"
    
    env_vars = env_to_json(env_file, output_file)
    
    # Print JSON to stdout
    print("\n📋 Environment Variables (JSON):")
    print(json.dumps(env_vars, indent=2))
    
    print(f"\n✅ JSON saved to: {output_file}")
    print(f"📊 Total variables: {len(env_vars)}")


