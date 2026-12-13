# Badges that answer a question

Use a small row of linked badges. Put decisions such as client/server requirements and incompatible loaders in text as well. Give each image meaningful alt text. Link to the underlying workflow, artefact list or licence, not the image service.

- **Is the default branch healthy?** Read the real workflow filename and triggers. For a GitHub push workflow, substitute the public repository, URL-encoded branch and filename in the [Actions pattern](https://docs.github.com/en/actions/how-tos/monitor-workflows/add-a-status-badge):

  ```md
  [![Checks on BRANCH](https://github.com/OWNER/REPO/actions/workflows/FILE/badge.svg?branch=BRANCH&event=push)](https://github.com/OWNER/REPO/actions/workflows/FILE)
  ```

  Use the event that the workflow actually runs. A passing build on one branch doesn't establish support for other loaders. A private badge may be unreadable outside its repository.
- **What can I download?** Choose the actual distribution channel. If GitHub Releases is authoritative, link a release badge to its release list. Otherwise prefer the public Modrinth or CurseForge listing. Use the [Shields catalogue](https://shields.io/) to verify the service, ID type and whether prereleases count. Label platform-specific download counts separately. No published files means no latest-release claim.
- **What is in this checkout?** For a value generated from local evidence, a [static badge](https://shields.io/badges/static-badge) uses `https://img.shields.io/badge/LABEL-VALUE-COLOR`. Encode spaces as `%20`, literal dashes as `--` and literal underscores as `__`. Refresh the badge in the same change as its source. Never use a fixed passing badge for a test result.

Use only public identifiers in hosted images. For a private project prefer local text. Inspect the rendered result and click each badge; an HTTP success can still be a badge saying “not found”. When offline, mark live rendering unchecked.
