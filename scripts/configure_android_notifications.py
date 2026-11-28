#!/usr/bin/env python3
"""Configure the generated Android app for flutter_local_notifications 23+."""

from pathlib import Path
import re
import sys


def find_block(text: str, name: str) -> tuple[int, int, int]:
    match = re.search(r"\\b" + re.escape(name) + r"\\s*\\{", text)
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


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: configure_android_notifications.py <source-directory>")

    app_dir = Path(sys.argv[1]) / "android" / "app"
    kotlin_gradle = app_dir / "build.gradle.kts"
    groovy_gradle = app_dir / "build.gradle"

    if kotlin_gradle.is_file():
        gradle = kotlin_gradle
        content = gradle.read_text(encoding="utf-8")
        content = ensure_statement(
            content, "compileOptions", "isCoreLibraryDesugaringEnabled = true"
        )
        content = ensure_statement(content, "defaultConfig", "multiDexEnabled = true")
        _, opening, closing = find_block(content, "dependencies")
        body = content[opening + 1 : closing]
        dependency = 'coreLibraryDesugaring("com.android.tools:desugar_jdk_libs:2.1.4")'
        if dependency not in body:
            content = content[:closing] + "\n    " + dependency + "\n" + content[closing:]
    elif groovy_gradle.is_file():
        gradle = groovy_gradle
        content = gradle.read_text(encoding="utf-8")
        content = ensure_statement(
            content, "compileOptions", "coreLibraryDesugaringEnabled true"
        )
        content = ensure_statement(content, "defaultConfig", "multiDexEnabled true")
        _, opening, closing = find_block(content, "dependencies")
        body = content[opening + 1 : closing]
        dependency = "coreLibraryDesugaring 'com.android.tools:desugar_jdk_libs:2.1.4'"
        if dependency not in body:
            content = content[:closing] + "\n    " + dependency + "\n" + content[closing:]
    else:
        raise SystemExit("Could not find android/app/build.gradle(.kts)")

    # The notifications plugin requires Android compile SDK 35 or later.
    literal_compile_sdk = re.search(r"compileSdk\\s*[= ]+\\s*(\\d+)", content)
    if literal_compile_sdk and int(literal_compile_sdk.group(1)) < 35:
        content = (
            content[: literal_compile_sdk.start(1)]
            + "35"
            + content[literal_compile_sdk.end(1) :]
        )

    gradle.write_text(content, encoding="utf-8")
    if "desugar_jdk_libs:2.1.4" not in content:
        raise SystemExit("Android core library desugaring dependency was not configured")
    if "LibraryDesugaringEnabled" not in content and "coreLibraryDesugaringEnabled" not in content:
        raise SystemExit("Android core library desugaring is not enabled")
    print(f"Configured Android notification desugaring in {gradle}")


if __name__ == "__main__":
    main()
