# Welcome to your Lovable project

## Project info

**URL**: https://lovable.dev/projects/REPLACE_WITH_PROJECT_ID

## How can I edit this code?

There are several ways of editing your application.

**Use Lovable**

Simply visit the [Lovable Project](https://lovable.dev/projects/REPLACE_WITH_PROJECT_ID) and start prompting.

Changes made via Lovable will be committed automatically to this repo.

**Use your preferred IDE**

If you want to work locally using your own IDE, you can clone this repo and push changes. Pushed changes will also be reflected in Lovable.

The only requirement is having Node.js & npm installed - [install with nvm](https://github.com/nvm-sh/nvm#installing-and-updating)

Follow these steps:

```sh
# Step 1: Clone the repository using the project's Git URL.
git clone <YOUR_GIT_URL>

# Step 2: Navigate to the project directory.
cd <YOUR_PROJECT_NAME>

# Step 3: Install the necessary dependencies.
npm i

# Step 4: Start the development server with auto-reloading and an instant preview.
npm run dev
```

**Edit a file directly in GitHub**

- Navigate to the desired file(s).
- Click the "Edit" button (pencil icon) at the top right of the file view.
- Make your changes and commit the changes.

**Use GitHub Codespaces**

- Navigate to the main page of your repository.
- Click on the "Code" button (green button) near the top right.
- Select the "Codespaces" tab.
- Click on "New codespace" to launch a new Codespace environment.
- Edit files directly within the Codespace and commit and push your changes once you're done.

## What technologies are used for this project?

This project is built with:

- Vite
- TypeScript
- React
- shadcn-ui
- Tailwind CSS

## How can I deploy this project?

Simply open [Lovable](https://lovable.dev/projects/REPLACE_WITH_PROJECT_ID) and click on Share -> Publish.

## Can I connect a custom domain to my Lovable project?

Yes, you can!

To connect a domain, navigate to Project > Settings > Domains and click Connect Domain.

Read more here: [Setting up a custom domain](https://docs.lovable.dev/features/custom-domain#custom-domain)

## How to Set Up Environment Variables for Azure Container Apps

To set up environment variables from a `.env` file for your Azure Container App, use the following script:

### Prerequisites

- Azure CLI installed and configured
- Logged in to Azure (`az login`)
- Appropriate permissions to manage Container Apps

### Script

Save this script as `setup-env-vars.sh` and make it executable:

```bash
#!/bin/bash

APP_NAME="glaze-web-app"
RG="divyanshu-ai-rg"
ENV_FILE=".env"

# 1) Turn .env into: --secrets key=value key2=value2 ...
SECRETS_ARGS=()
KEY_TO_SECRET=()

while IFS= read -r line || [ -n "$line" ]; do
  # trim
  line="$(echo "$line" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')"
  # skip blanks/comments
  [ -z "$line" ] && continue
  echo "$line" | grep -qE '^(#|//)' && continue
  # only KEY=VALUE
  echo "$line" | grep -q '=' || continue

  key="${line%%=*}"
  val="${line#*=}"

  # strip surrounding quotes
  val="$(echo "$val" | sed -e 's/^"//' -e 's/"$//' -e "s/^'//" -e "s/'$//")"

  # secret name rules -> lowercase + hyphen safe
  secret_name="$(echo "$key" | tr '[:upper:]' '[:lower:]' | sed 's/[^a-z0-9-]/-/g')"

  SECRETS_ARGS+=("$secret_name=$val")
  KEY_TO_SECRET+=("$key=$secret_name")
done < "$ENV_FILE"

# 2) Set secrets on container app
az containerapp secret set \
  -n "$APP_NAME" -g "$RG" \
  --secrets "${SECRETS_ARGS[@]}"

# 3) Map env vars to secretrefs (creates a new revision)
SET_ENV_ARGS=()
for kv in "${KEY_TO_SECRET[@]}"; do
  key="${kv%%=*}"
  secret_name="${kv#*=}"
  SET_ENV_ARGS+=("$key=secretref:$secret_name")
done

az containerapp update \
  -n "$APP_NAME" -g "$RG" \
  --set-env-vars "${SET_ENV_ARGS[@]}"
```

### Usage

1. **Update the variables** in the script:
   - `APP_NAME`: Your Azure Container App name (default: `glaze-web-app`)
   - `RG`: Your Azure Resource Group name (default: `divyanshu-ai-rg`)
   - `ENV_FILE`: Path to your `.env` file (default: `.env`)

2. **Make the script executable**:
   ```bash
   chmod +x setup-env-vars.sh
   ```

3. **Run the script**:
   ```bash
   ./setup-env-vars.sh
   ```

### What the Script Does

1. **Reads your `.env` file** and parses `KEY=VALUE` pairs
2. **Creates secrets** in Azure Container App (converts keys to lowercase, hyphen-safe format)
3. **Maps environment variables** to secret references, creating a new revision

### Notes

- The script skips blank lines and comments (lines starting with `#` or `//`)
- Secret names are automatically converted to lowercase and made URL-safe
- Running this script creates a new revision of your Container App
- Make sure your `.env` file is in the same directory as the script, or update the `ENV_FILE` path
