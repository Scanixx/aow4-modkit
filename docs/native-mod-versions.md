# Native mod versions

ModProject.version now feeds both launcher metadata and native ACP fields.
Official Package Manager serialization identifies field 24 as FVersionMinor,
field 25 as FVersionMajor and field 40 as FBuildNumber. Field 39 is FModPriority;
it is not a version component. Old toolkit defaults produced native 0.2.2 even
when metadata.json had the correct release version.

| Author version | Native major.minor.build |
| --- | --- |
| 0.0.7 | 0.0.7 |
| 0.16 | 0.16.0 |
| 0.5 | 0.5.0 |
| 0.1.0a4 | 0.1.0 |

ACP supports integer components only. Pre-release labels remain in JSON; a
four-component numeric version is rejected. Existing PROFILE_24/25/40 names
remain compatibility aliases for VERSION_MINOR/MAJOR/BUILD_NUMBER.

An old save can still show Expected version 0.2.2 because that value is stored
in the save. The installed package's version is separate. Replacing an old
mod with a separately identified test mod also triggers missing/extra-mod
messages independently of version correctness. No save files are rewritten.
