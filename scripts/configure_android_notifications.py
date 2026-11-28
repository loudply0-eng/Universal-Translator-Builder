#!/usr/bin/env python3
"""Configure the generated Android app for flutter_local_notifications 22+."""

from pathlib import Path
import re
import sys


def find_block(text: str, name: str) -> tuple[int, int, int]:
    match = re.search(r"\b" + re.escape(name) + r"\s*\{", text)
    if not match:
        raise SystemExit(f"Could not locate Android Gradle {name} block")
    opening = text.find("{", match.start())
    depth = 0
    for index in range(opening, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return match.start(), opening, index
    raise SystemExit(f"Unclosed Android Gradle {name} block")


def ensure_statement(text: str, block_name: str, statement: str) -> str:
    _, opening, closing = find_block(text, block_name)
    block = text[opening + 1 : closing]
    if statement not in block:
        text = text[: opening + 1] + "\n        " + statement + text[opening + 1 :]
    return text


def version_tuple(value: str) -> tuple[int, ...]:
    return tuple(int(part) for part in value.split("."))


def configure_android_gradle(source: Path) -> None:
    app_dir = source / "android" / "app"
    kotlin_gradle = app_dir / "build.gradle.kts"
    groovy_gradle = app_dir / "build.gradle"

    if kotlin_gradle.is_file():
        gradle = kotlin_gradle
        content = gradle.read_text(encoding="utf-8")
        content = ensure_statement(
            content, "compileOptions", "isCoreLibraryDesugaringEnabled = true"
        )
        content = ensure_statement(content, "defaultConfig", "multiDexEnabled = true")
        dependency = 'coreLibraryDesugaring("com.android.tools:desugar_jdk_libs:2.1.4")'
        try:
            _, opening, closing = find_block(content, "dependencies")
        except SystemExit:
            content = content.rstrip() + "\n\ndependencies {\n    " + dependency + "\n}\n"
        else:
            body = content[opening + 1 : closing]
            if dependency not in body:
                content = content[:closing] + "\n    " + dependency + "\n" + content[closing:]
        content = content.replace(
            "compileSdk = flutter.compileSdkVersion",
            "compileSdk = maxOf(flutter.compileSdkVersion, 36)",
        )
        content = content.replace(
            "minSdk = flutter.minSdkVersion",
            "minSdk = maxOf(flutter.minSdkVersion, 24)",
        )
    elif groovy_gradle.is_file():
        gradle = groovy_gradle
        content = gradle.read_text(encoding="utf-8")
        content = ensure_statement(
            content, "compileOptions", "coreLibraryDesugaringEnabled true"
        )
        content = ensure_statement(content, "defaultConfig", "multiDexEnabled true")
        dependency = "coreLibraryDesugaring 'com.android.tools:desugar_jdk_libs:2.1.4'"
        try:
            _, opening, closing = find_block(content, "dependencies")
        except SystemExit:
            content = content.rstrip() + "\n\ndependencies {\n    " + dependency + "\n}\n"
        else:
            body = content[opening + 1 : closing]
            if dependency not in body:
                content = content[:closing] + "\n    " + dependency + "\n" + content[closing:]
        content = content.replace(
            "compileSdkVersion flutter.compileSdkVersion",
            "compileSdkVersion Math.max(flutter.compileSdkVersion, 36)",
        )
        content = content.replace(
            "minSdkVersion flutter.minSdkVersion",
            "minSdkVersion Math.max(flutter.minSdkVersion, 24)",
        )
    else:
        raise SystemExit("Could not find android/app/build.gradle(.kts)")

    # The Android runtime for plugin 22 requires compile SDK 36 or newer.
    literal_compile_sdk = re.search(r"compileSdk(?:Version)?\s*[= ]+\s*(\d+)", content)
    if literal_compile_sdk and int(literal_compile_sdk.group(1)) < 36:
        content = (
            content[: literal_compile_sdk.start(1)]
            + "36"
            + content[literal_compile_sdk.end(1) :]
        )

    literal_min_sdk = re.search(r"minSdk(?:Version)?\s*[= ]+\s*(\d+)", content)
    if literal_min_sdk and int(literal_min_sdk.group(1)) < 24:
        content = (
            content[: literal_min_sdk.start(1)]
            + "24"
            + content[literal_min_sdk.end(1) :]
        )

    gradle.write_text(content, encoding="utf-8")
    if "desugar_jdk_libs:2.1.4" not in content:
        raise SystemExit("Android core library desugaring dependency was not configured")
    if "LibraryDesugaringEnabled" not in content and "coreLibraryDesugaringEnabled" not in content:
        raise SystemExit("Android core library desugaring is not enabled")


def configure_android_plugin_version(source: Path) -> None:
    settings_files = [
        source / "android" / "settings.gradle.kts",
        source / "android" / "settings.gradle",
    ]
    pattern = re.compile(
        r'(id\s*\(?\s*["\']com\.android\.application["\']\s*\)?\s+version\s+["\'])([0-9.]+)(["\']\s+apply false)'
    )
    for settings in settings_files:
        if not settings.is_file():
            continue
        content = settings.read_text(encoding="utf-8")
        match = pattern.search(content)
        if not match:
            raise SystemExit("Could not verify Android Gradle Plugin version")
        current = match.group(2)
        if version_tuple(current) < (9, 1, 1):
            content = (
                content[: match.start(2)]
                + "9.1.1"
                + content[match.end(2) :]
            )
            settings.write_text(content, encoding="utf-8")
        break
    else:
        raise SystemExit("Could not find Android Gradle settings file")

    wrapper = source / "android" / "gradle" / "wrapper" / "gradle-wrapper.properties"
    if wrapper.is_file():
        wrapper_content = wrapper.read_text(encoding="utf-8")
        wrapper_match = re.search(
            r"(gradle-)([0-9.]+)(-(?:all|bin)\.zip)",
            wrapper_content,
        )
        if not wrapper_match:
            raise SystemExit("Could not determine the Gradle wrapper version")
        if version_tuple(wrapper_match.group(2)) < (9, 3, 1):
            wrapper_content = (
                wrapper_content[: wrapper_match.start(2)]
                + "9.3.1"
                + wrapper_content[wrapper_match.end(2) :]
            )
            wrapper.write_text(wrapper_content, encoding="utf-8")
    else:
        raise SystemExit("Could not find the Gradle wrapper properties file")


def configure_notification_permission(source: Path) -> None:
    manifest = source / "android" / "app" / "src" / "main" / "AndroidManifest.xml"
    if not manifest.is_file():
        raise SystemExit("Android main manifest is missing")
    content = manifest.read_text(encoding="utf-8")
    permission = '    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />'
    if "android.permission.POST_NOTIFICATIONS" not in content:
        if "<application" not in content:
            raise SystemExit("Could not locate application element in Android manifest")
        content = content.replace("<application", permission + "\n    <application", 1)
        manifest.write_text(content, encoding="utf-8")
    if "android.permission.POST_NOTIFICATIONS" not in content:
        raise SystemExit("Android notification permission was not configured")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: configure_android_notifications.py <source-directory>")
    source = Path(sys.argv[1])
    configure_android_plugin_version(source)
    configure_android_gradle(source)
    configure_notification_permission(source)
    print("Configured Android Gradle compatibility and notification permission.")


if __name__ == "__main__":
    main()
