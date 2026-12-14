---
name: maven-nexus-dependency-update
description: 'Update one or more internal Maven dependencies from Nexus using nexus_get_component_versions, selecting the newest version compatible with the project Spring Boot major.minor line. Use for prompts like update com.group:artifact, update a group, or update by friendly group name.'
argument-hint: 'Dependency selector (group:artifact, group only, or friendly group name) and optional project path'
user-invocable: true
disable-model-invocation: true
---

# Maven Nexus Dependency Update

## What This Skill Produces
This skill updates one or more internal corporate Maven dependencies in a local project to the latest available version that is compatible with the project Spring Boot `major.minor` line.

It is designed for dependencies published in Nexus and resolves versions through `#nexus_get_component_versions`.

## When To Use
Use this skill when the user asks to update internal Maven libraries and any of these input styles are used:
- Full coordinate: `groupId:artifactId`
- Group only: `groupId`
- Friendly group name: for example `matera-commons-security`

## Required Tool Contracts
Always call `#nexus_get_component_versions` with:
- `repository = "releases"`
- `format = "maven2"`
- `group = <derived or explicit>`
- `name = <derived or explicit>`

To inspect a specific candidate version POM, use fetch with:
```text
https://awslnxnxs01.matera.com:8443/repository/releases/${groupWithSlashes}/${name}/${version}/${name}-${version}.pom
```
Where `groupWithSlashes` is `group` with `.` replaced by `/`.

## Procedure
1. Parse user intent and normalize targets.
2. Check for coordinate migration in `./replaced-dependencies.csv`.
3. Resolve `group` and `name` for each library target.
4. Detect the local project Spring Boot version and normalize to `major.minor`.
5. Query all available versions from Nexus.
6. Load compatibility overrides from `./specific-versions.csv`.
7. Find the newest dependency version compatible with the project Spring Boot line.
8. Update local `pom.xml` (or parent-managed property) safely.
9. Validate and report changes.

## Step 1: Parse User Intent
Determine whether the user provided:
- Explicit `group:name`
- Group only
- Friendly group name

If a single request maps to multiple artifacts, process all resolved artifacts.

## Step 2: Check for coordinate migration
Load [replaced-dependencies.csv](./replaced-dependencies.csv) and parse rows with columns:
- `old_group`
- `old_name`
- `new_group`
- `new_name`

For the user-provided coordinate (`group`, `name`), search for a matching row where `old_group` and `old_name` match the input.

If a match is found:
- Replace the old coordinate with the new one (`new_group`, `new_name`).
- Record a migration note for reporting to the user.
- Continue the procedure with the new coordinate.

If no match is found:
- Continue with the original coordinate (no migration).

Example:
- User requests: `com.matera.sca:sca-api-gateway`
- CSV match: `old_group=com.matera.sca`, `old_name=sca-api-gateway` → `new_group=com.matera.sca.commons`, `new_name=sca-commons-gateway`
- Proceed with `com.matera.sca.commons:sca-commons-gateway`

## Step 3: Resolve group and artifact name
### Case A: Explicit `group:name`
Use the values directly.

### Case B: Group only
Inspect the local project `pom.xml` and parent POM chain to find dependencies or dependencyManagement entries matching the group.

Resolution rules:
- Prefer artifacts already used by the local project.
- If multiple artifacts share one version property, capture this property link and update all artifacts linked to the same property in one change.

### Case C: Friendly group name
Do a best-effort match by inspecting `pom.xml` and parent POM chain:
- Match by group, artifact, BOM names, and version property names.
- Prefer exact token matches, then partial matches.
- If ambiguity remains, return top candidates and ask for confirmation before editing.

## Step 4: Discover Project Spring Boot line
Extract the project Spring Boot version from local project metadata, checking in this order:
- `properties.spring-boot.version`
- Spring Boot parent version
- Imported Spring Boot BOM version
- Version properties that reference Spring Boot

Normalize to `major.minor`:
- Example: `3.3.10` -> `3.3`

If Spring Boot version cannot be resolved, stop and ask for it explicitly.

## Step 5: Get available versions from Nexus
For each resolved library target (`group`, `name`):
- Call `#nexus_get_component_versions` with fixed `repository` and `format`.
- Collect all returned versions.
- Sort descending by semantic version preference.
- Exclude pre-release versions with `-RC` or `-SNAPSHOT` suffix.

## Step 6: Load compatibility overrides from CSV
Load [specific-versions.csv](./specific-versions.csv) and parse rows with columns:
- `group`
- `name`
- `spring-boot` (normalized `major.minor`)
- `first compatible version`

For the current target dependency (`group`, `name`), build ordered compatibility thresholds by Spring Boot line.

Interpretation rule:
- A row defines the first dependency version that supports that Spring Boot line.
- For a given Spring Boot line `X`, compatible dependency versions are:
	- `>= firstCompatible(X)`
	- `< firstCompatible(next higher mapped Spring Boot line)` when a higher line exists in CSV

Example from CSV:
- `com.matera.commons.security:matera-commons-security-parent`
- Spring Boot `3.3` starts at dependency version `3.5.0`

If there is no CSV row for a target dependency, use the POM-inspection fallback from Step 7.

## Step 7: Compatibility resolution algorithm
For each dependency target:
1. If CSV overrides exist for the target dependency and include the project Spring Boot line:
2. Compute the compatibility range from CSV thresholds.
3. From Nexus versions, select the highest version inside the computed range.
4. If found, select it and stop.
5. Otherwise (no CSV row for target/project line, or range has no available versions), run fallback:
6. Start from the latest available version.
7. Download that version POM via fetch URL template.
8. Inspect the dependency POM and infer its Spring Boot version, prioritizing the dependency parent POM.
9. If needed, inspect parent-managed properties and imported BOM references.
10. Normalize library Spring Boot to `major.minor`.
11. If library line equals project line, select this dependency version and stop.
12. If not equal, move to the latest version from the previous dependency major line and repeat.

Fallback behavior:
- If no compatible version is found across all major lines, do not update automatically; report incompatibility and nearest candidates.

Example expected outcomes:
- For dependencies mapped in [specific-versions.csv](./specific-versions.csv), select the latest Nexus version within the CSV-derived compatibility range.
- For dependencies not mapped in CSV, use POM-inspection fallback to infer compatibility.

## Step 8: Apply updates to local project
Apply the smallest safe change:
- If version is controlled by a property, update the property value once.
- If version is inline in dependency/dependencyManagement, update that specific version.
- If multiple dependencies are tied to one property, update that property and apply the change to all linked artifacts.

Preserve XML formatting and avoid unrelated edits.

## Step 9: Validation and completion checks
Run lightweight checks after edits:
- Verify target versions were changed in `pom.xml` or parent-managed property file.
- Validate effective dependency resolution (for example with Maven dependency tree/effective POM command).
- Ensure no target dependency remains on an incompatible Spring Boot line.

## Output format
Return a concise report per dependency:
- Migration note (if coordinate was migrated, show `old_group:old_name → new_group:new_name`)
- Target dependency (`group:name`)
- Old version
- New version
- Project Spring Boot line (`major.minor.x`)
- Evidence of compatibility (where it was found in dependency POM)
- Updated file paths

## Ambiguity handling
Ask before editing when:
- Friendly name resolves to unrelated groups.
- Multiple equally likely artifacts are found and they are not tied by a shared version property.
- Spring Boot version cannot be inferred.
- Nexus returns no versions.

## Safety rules
- Never change dependencies outside resolved targets.
- Never downgrade unless required by compatibility and explicitly acknowledged.
- Never pin to `latest` or dynamic versions.
- Prefer deterministic, reproducible version updates.
