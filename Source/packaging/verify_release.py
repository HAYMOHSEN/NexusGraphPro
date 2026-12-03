"""Verify that the Store MSIX, signed test copy and portable ZIP share one payload."""
import hashlib
from pathlib import Path
import sys
from urllib.parse import unquote
import xml.etree.ElementTree as ET
import zipfile

import pefile


def verify_dpi_manifest(executable):
    with pefile.PE(data=executable, fast_load=True) as pe:
        pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_RESOURCE"]])
        manifests = next(e for e in pe.DIRECTORY_ENTRY_RESOURCE.entries if e.id == 24)
        process_manifest = next(e for e in manifests.directory.entries if e.id == 1)
        for language in process_manifest.directory.entries:
            entry = language.data.struct
            manifest = ET.fromstring(pe.get_data(entry.OffsetToData, entry.Size))
            settings = manifest.find(".//{urn:schemas-microsoft-com:asm.v3}windowsSettings")
            ns = "http://schemas.microsoft.com/SMI/"
            assert settings is not None, "Executable manifest lacks windowsSettings"
            assert settings.findtext(f"{{{ns}2016/WindowsSettings}}dpiAwareness") == "PerMonitorV2"
            assert settings.findtext(f"{{{ns}2005/WindowsSettings}}dpiAware") == "true/pm"


def content(archive, msix):
    with zipfile.ZipFile(archive) as z:
        items = {}
        for info in z.infolist():
            if info.is_dir():
                continue
            name = info.filename.replace("\\", "/")
            if msix:
                name = unquote(name)
            if name in items:
                raise ValueError(f"Duplicate entry {name}")
            items[name] = hashlib.sha256(z.read(info)).digest()
        return items


def verify(candidate, signed, portable):
    primary = content(candidate, True)
    side = content(signed, True)
    assert "AppxSignature.p7x" not in primary and "AppxSignature.p7x" in side
    if "AppxMetadata/CodeIntegrity.cat" not in primary:
        side.pop("AppxMetadata/CodeIntegrity.cat", None)
    for key in ("AppxSignature.p7x", "[Content_Types].xml"):
        primary.pop(key, None)
        side.pop(key, None)
    assert primary == side, "Signed package payload differs"
    program = {k: v for k, v in primary.items() if k.startswith("NexusGraphPro/")}
    zipped = content(portable, False)
    assert program == zipped, f"Portable payload differs: {set(program) ^ set(zipped)}"
    with zipfile.ZipFile(candidate) as z:
        verify_dpi_manifest(z.read("NexusGraphPro/NexusGraphPro.exe"))
        manifest = ET.fromstring(z.read("AppxManifest.xml"))
        ident = manifest.find("{*}Identity")
        assert ident.attrib == dict(Name="Jotech.NexusGraphPro", Publisher="CN=73B709AB-BF94-4318-AE43-BAAA136F59D9",
                                   Version="2.0.0.0", ProcessorArchitecture="x64")
        assert [n.attrib["Name"] for n in manifest.find("{*}Capabilities")] == ["runFullTrust"]
    print(f"PASS {len(program)} application files are byte-identical across all three artifacts.")
    print("PASS executable resource #1 declares PerMonitorV2 and true/pm.")
    print("PASS matching block map, manifest, resource index, and package assets in signed and unsigned copies.")
    for p in (candidate, signed, portable):
        print(hashlib.sha256(p.read_bytes()).hexdigest(), p.name)


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:]))
