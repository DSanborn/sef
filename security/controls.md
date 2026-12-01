# Security and supply-chain controls

Choose controls by asset, exposure and release target. The foundation runs trusted project code and handles verification evidence and optionally tracker credentials. Record where an untrusted contributor, artifact, external service or agent crosses into a privileged runner. Use [the threat-model worksheet](../templates/governance/threat-model.md) and link a security requirement and denial observation to each material boundary.

| Applicability | Control and evidence |
|---|---|
| All adopters | Review changes, preserve source and CI identities, run deterministic negative controls. Keep tokens out of Git and logs. Use a restricted account, modifiable workspace and bounded process tree. The built-in file/credential-pattern check gives a small offline hygiene signal. |
| Dependency-bearing products | Pin package and toolchain versions. Check resolved production dependencies, advisories and transitive licenses. Capture scanner version and data timestamp. Re-run on a fresh advisory database for promotion. |
| Released software or SDKs | Inspect actual shipped bytes, compare digest and provenance, test ordinary behavior and a prior consumer. Protect signing identity and verify signatures at installation. |
| Containers and infrastructure | Scan the final image digest, base OS, application dependencies and declarative configuration. Restrict runtime privileges and build secrets. Enforce access to repository, registry and retained evidence. |
| Services and personal data | Test authorization, least privilege, rotation/revocation and recovery; limit retention. Maintain an incident path for an exposed credential or compromised build identity. |

The optional [scan job](scan.sh) runs Gitleaks, Bandit, Trivy and Syft on the foundation and release image. It emits CycloneDX JSON and evaluates licenses against an explicit reviewed allowlist. Point a consumer's SAST scope at its own code and language. The [license checker](check_licenses.py) treats unknown licenses, missing licenses or unapproved expressions as review items. The example allowlist is a sample policy. Specify current scanner database age and maximum permitted risk in the consuming CI. The local built-in secret patterns do not replace a full scanner.

## Standards selection

- **NIST SSDF 1.1, SP 800-218** supplies a secure-development vocabulary. Apply preparation, protection, production and response practices to the adopter's risk exposure. Map controls to evidence in the assessment. [NIST publication](https://csrc.nist.gov/pubs/sp/800/218/final)
- **NIST CSF 2.0** helps service and infrastructure operators organize governance, identification, protection, detection, response and recovery. Define the target profile and ownership for the services actually operated. [NIST CSF](https://www.nist.gov/cyberframework)
- **SLSA 1.2** supplies source and build tracks for released artifacts. Capture build provenance and verify subject digest, builder and inputs. A locally reproducible archive alone does not establish a hosted build level. [SLSA specification](https://slsa.dev/spec/v1.2/)
- **CycloneDX 1.6** is a supported example interchange target for release inventory. Record the generator's actual specification version and component coverage. Use the organization's approved license policy for identified components. [CycloneDX specification](https://cyclonedx.org/specification/overview/)

Record framework version, applicable systems, selected controls, exception owner and expiry. An assessment demonstrates the stated checks and their limits. Formal compliance or certification requires the adopter's own scope and authority.
