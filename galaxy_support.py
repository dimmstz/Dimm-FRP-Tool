"""Samsung Galaxy family and SoC identification using Android-reported properties."""
import re

_MODEL_RE = re.compile(r"\b(?:SM-([A-Z])|GT-([A-Z]))([A-Z0-9]{3,})\b", re.I)
_SOC_MAP = {
    "SM7225": "Qualcomm Snapdragon 750G", "SM7125": "Qualcomm Snapdragon 720G",
    "SM7150": "Qualcomm Snapdragon 732G", "SM8250": "Qualcomm Snapdragon 865",
    "SM8350": "Qualcomm Snapdragon 888", "SM8450": "Qualcomm Snapdragon 8 Gen 1",
    "SM8475": "Qualcomm Snapdragon 8+ Gen 1", "SM8550": "Qualcomm Snapdragon 8 Gen 2",
    "SM8650": "Qualcomm Snapdragon 8 Gen 3", "SM8750": "Qualcomm Snapdragon 8 Elite",
    "SM6375": "Qualcomm Snapdragon 695", "SM6225": "Qualcomm Snapdragon 680",
    "SM6115": "Qualcomm Snapdragon 662", "SM4250": "Qualcomm Snapdragon 460",
    "S5E3830": "Samsung Exynos 850", "S5E9611": "Samsung Exynos 9611",
    "S5E9630": "Samsung Exynos 9610", "S5E9815": "Samsung Exynos 9825",
    "S5E9830": "Samsung Exynos 990", "S5E9840": "Samsung Exynos 2100",
    "S5E9945": "Samsung Exynos 2200", "S5E9955": "Samsung Exynos 2400",
    "MT6765": "MediaTek Helio P35", "MT6768": "MediaTek Helio G80",
    "MT6781": "MediaTek Helio G96", "MT6789": "MediaTek Helio G99",
    "MT6833": "MediaTek Dimensity 700", "MT6853": "MediaTek Dimensity 720",
    "MT6877": "MediaTek Dimensity 900", "MT6893": "MediaTek Dimensity 1200",
    "MT6895": "MediaTek Dimensity 8100", "MT6983": "MediaTek Dimensity 9000",
    "MT6985": "MediaTek Dimensity 9200", "MT6989": "MediaTek Dimensity 9300",
}
_GPU_MAP = {
    "SM7225": "Qualcomm Adreno 619", "SM7125": "Qualcomm Adreno 618",
    "SM7150": "Qualcomm Adreno 618", "SM8250": "Qualcomm Adreno 650",
    "SM8350": "Qualcomm Adreno 660", "SM8450": "Qualcomm Adreno 730",
    "SM8475": "Qualcomm Adreno 730", "SM8550": "Qualcomm Adreno 740",
    "SM8650": "Qualcomm Adreno 750", "SM8750": "Qualcomm Adreno 830",
    "S5E9945": "Samsung Xclipse 920", "S5E9955": "Samsung Xclipse 940",
}
_FAMILIES = {
    "S": "Galaxy S", "Z": "Galaxy Z", "A": "Galaxy A",
    "M": "Galaxy M", "E": "Galaxy F", "F": "Galaxy Z",
    "N": "Galaxy Note", "X": "Galaxy Tab", "T": "Galaxy Tab",
}


def identify_galaxy(model="", manufacturer="", device="", product="", hardware="",
                    board="", soc_model="", soc_manufacturer="", boot_hardware=""):
    model_text = str(model or "").strip().upper()
    all_text = " ".join(str(v or "") for v in (
        model, device, product, hardware, board, soc_model, soc_manufacturer, boot_hardware
    )).upper()
    match = _MODEL_RE.search(model_text) or _MODEL_RE.search(all_text)
    is_samsung = (str(manufacturer or "").strip().lower() == "samsung"
                  or model_text.startswith(("SM-", "GT-")) or bool(match))
    family = None
    model_code = model_text or None
    if match:
        prefix = match.group(1) or match.group(2)
        if model_text.startswith("GT-"):
            family = "Galaxy Tab"
        elif "XCOVER" in all_text:
            family = "Galaxy XCover"
        else:
            family = _FAMILIES.get(prefix, "Samsung Galaxy")
        if not model_code:
            model_code = match.group(0)
    elif is_samsung:
        family = "Samsung Galaxy"
    soc_id = next((key for key in sorted(_SOC_MAP, key=len, reverse=True)
                   if re.search(r"(?<![A-Z0-9])" + re.escape(key) + r"(?![A-Z0-9])", all_text)), None)
    soc = _SOC_MAP.get(soc_id) if soc_id else None
    gpu = _GPU_MAP.get(soc_id) if soc_id else None
    if family:
        summary = f"{family} • modelo {model_code or 'não informado'}"
        summary += f" • {soc}" if soc else " • SoC não identificado"
        if gpu:
            summary += f" • {gpu}"
    elif is_samsung:
        summary = f"Samsung Galaxy • modelo {model_code or 'não informado'} • SoC não identificado"
    else:
        summary = classify_device(model, manufacturer, hardware, soc_model or board)
    return {
        "is_samsung": bool(is_samsung), "family": family, "model_code": model_code,
        "soc_id": soc_id, "soc": soc, "gpu": gpu, "summary": summary,
        "identification_source": "propriedades Android reportadas; valores desconhecidos não são inferidos",
    }


def classify_device(model="", manufacturer="", hardware="", platform=""):
    model = str(model or "").strip()
    manufacturer = str(manufacturer or "").strip()
    values = " ".join((str(hardware or ""), str(platform or ""))).upper()
    chipset = next((name for marker, name in _SOC_MAP.items() if marker in values), None)
    if chipset:
        return f"{chipset} • {manufacturer or 'fabricante não informado'} • {model or 'modelo não informado'}"
    if model.upper().startswith(("SM-", "GT-")) or manufacturer.lower() == "samsung":
        return f"Samsung Galaxy / modelo {model or 'não informado'}"
    if manufacturer:
        suffix = f" • plataforma {platform}" if platform else ""
        return f"{manufacturer} / modelo {model or 'não informado'}{suffix}"
    if model:
        return f"Modelo {model} (fabricante não confirmado)"
    return f"Plataforma {platform} (fabricante/modelo não confirmados)" if platform else "Dispositivo Android não identificado"
