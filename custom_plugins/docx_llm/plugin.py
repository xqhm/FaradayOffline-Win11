"""
Faraday custom plugin: import DOCX/PDF penetration reports through the
offline report_importer pipeline (rules + optional local OpenAI-compatible model).

Place this folder under the Faraday custom plugins directory and set
[reports] custom_plugins_folder to that parent directory.

Environment variables:
  FARADAY_REPORT_LLM_URL   e.g. http://127.0.0.1:11434/v1/chat/completions
  FARADAY_REPORT_LLM_MODEL default qwen2.5-3b-local
  FARADAY_REPORT_LLM_MODE  prefer|fallback (default prefer)
  FARADAY_REPORT_PARSER    builtin|auto|liteparse (default builtin)
  FARADAY_LIT_BIN          path to `lit` (only for parser=liteparse)
  TESSDATA_PREFIX          Tesseract data dir (only for OCR)
"""

import json
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path

from faraday_plugins.plugins.plugin import PluginBase

PLUGIN_DIR = Path(__file__).resolve().parent
if str(PLUGIN_DIR) not in sys.path:
    sys.path.insert(0, str(PLUGIN_DIR))

import report_importer as importer  # noqa: E402


def _is_xlsx(path: Path) -> bool:
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        return True
    try:
        with zipfile.ZipFile(path) as archive:
            return "xl/workbook.xml" in archive.namelist()
    except (zipfile.BadZipFile, OSError):
        return False


class DocxLLMPlugin(PluginBase):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.id = "docx_llm"
        self.name = "DOCX/PDF Local Model Importer"
        self.plugin_version = "1.0"
        self.auto_load = True
        self.open_options = {"mode": "rb"}

    def report_belongs_to(self, extension="", files_in_zip=None, **kwargs):
        if (extension or "").lower() in (".docx", ".pdf", ".xlsx", ".xlsm"):
            return True
        if files_in_zip and ("word/document.xml" in files_in_zip
                             or "xl/workbook.xml" in files_in_zip):
            return True
        # Faraday's secure_filename() may strip the extension from a
        # pure-Chinese filename, so sniff the PDF magic bytes as well.
        report_path = kwargs.get("report_path")
        if report_path:
            try:
                with open(report_path, "rb") as handle:
                    if handle.read(8).startswith(b"%PDF"):
                        return True
            except OSError:
                pass
        return False

    @classmethod
    def get_host_vuln_cache_id(cls, host_id, vuln):
        # Include external_id/status so spreadsheet rows that share the same
        # name+host are not collapsed by the plugin cache.
        vuln_copy = vuln.copy()
        vuln_copy.update({"host_cache_id": host_id})
        return cls._get_dict_hash(vuln_copy, [
            "host_cache_id", "name", "desc", "website", "path", "pname",
            "method", "external_id", "status"])

    @classmethod
    def get_service_vuln_cache_id(cls, host_id, service_id, vuln):
        vuln_copy = vuln.copy()
        vuln_copy.update({"host_cache_id": host_id, "service_cache_id": service_id})
        return cls._get_dict_hash(vuln_copy, [
            "host_cache_id", "service_cache_id", "name", "desc", "website",
            "path", "pname", "method", "external_id", "status"])

    def _parse_filename(self, filename):
        path = Path(filename)
        source_report = re.sub(r"^[A-Z0-9]{12}_", "", path.name)
        # upload_reports.py writes the browser's original filename next to the
        # sanitized one; secure_filename() drops Chinese characters.
        original_path = path.with_name(path.name + ".orig")
        if original_path.is_file():
            try:
                original = original_path.read_text(encoding="utf-8").strip()
                if original:
                    source_report = original
            except OSError:
                pass
        rules = importer.load_rules(PLUGIN_DIR / "rules.json")
        # No hard-coded template: the local model (or generic rules) handles it.
        rules["_use_template"] = os.environ.get("FARADAY_REPORT_USE_TEMPLATE", "0") == "1"

        llm_url = os.environ.get("FARADAY_REPORT_LLM_URL", "").strip()
        llm_cfg = None
        if llm_url:
            llm_cfg = {
                "url": llm_url,
                "model": os.environ.get("FARADAY_REPORT_LLM_MODEL", "qwen2.5-3b-local"),
                "api_key": os.environ.get("FARADAY_REPORT_LLM_API_KEY") or None,
                "mode": os.environ.get("FARADAY_REPORT_LLM_MODE", "prefer"),
                "timeout": int(os.environ.get("FARADAY_REPORT_LLM_TIMEOUT", "300")),
                "max_chars": int(os.environ.get("FARADAY_REPORT_LLM_MAX_CHARS", "3000")),
                "max_tokens": int(os.environ.get("FARADAY_REPORT_LLM_MAX_TOKENS", "0")),
                "parallel": int(os.environ.get("FARADAY_REPORT_LLM_PARALLEL", "2")),
                "num_ctx": int(os.environ.get("FARADAY_REPORT_LLM_NUM_CTX", "4096")),
                "vision": False,
                "vision_model": None,
            }

        parser_cfg = {
            "mode": os.environ.get("FARADAY_REPORT_PARSER", "builtin"),
            "lit_bin": os.environ.get("FARADAY_LIT_BIN", "lit"),
            "ocr_language": os.environ.get("FARADAY_OCR_LANGUAGE", "chi_sim+eng"),
            "tessdata_path": os.environ.get("TESSDATA_PREFIX"),
            "no_ocr": False,
            "ocr_server_url": None,
            "timeout": int(os.environ.get("FARADAY_LIT_TIMEOUT", "600")),
            "workdir": os.environ.get("FARADAY_LIT_WORKDIR",
                                      tempfile.mkdtemp(prefix="faraday_lit_")),
            "password": None,
            "extract_images": False,
            "offline": True,
            "auto_ocr": True,
        }

        out_dir = Path(tempfile.mkdtemp(prefix="faraday_docx_"))
        out = out_dir / "report_faraday_csv.csv"
        preview_path = Path(str(path) + ".preview.html")
        is_xlsx = _is_xlsx(path)
        if is_xlsx and llm_cfg:
            # Model-driven table extraction; rules fill any row the model missed.
            try:
                blocks, _images = importer.extract(path)
                rules_vulns = importer.process_file(
                    path, out, rules, as_json=False, force=True,
                    default_severity="unclassified", llm=None,
                    parser_cfg=parser_cfg, preview_path=preview_path,
                    preview_title=source_report)
                model_vulns = importer.llm_parse_table(blocks, rules, llm_cfg)
                vulns = (importer.merge_vulns(rules_vulns, model_vulns, "fallback")
                         if model_vulns else rules_vulns)
            except SystemExit as exc:
                self.logger.error("report_importer aborted: %s", exc)
                return
            except Exception as exc:  # noqa: BLE001
                self.logger.error("xlsx import failed: %s", exc)
                return
            self._write_owner_map(path, vulns)
            self._add_vulns(vulns, append_external_id=True, source_report=source_report)
            return
        try:
            vulns = importer.process_file(
                path, out, rules, as_json=False,
                force=bool(llm_cfg), default_severity="unclassified",
                llm=llm_cfg, parser_cfg=parser_cfg,
                preview_path=preview_path, preview_title=source_report,
            )
        except SystemExit as exc:
            # Never kill the Celery child because an optional parser is missing.
            self.logger.error("report_importer aborted: %s", exc)
            return
        except Exception as exc:  # noqa: BLE001
            self.logger.error("report import failed: %s", exc)
            return
        self._write_owner_map(path, vulns)
        self._add_vulns(vulns, append_external_id=is_xlsx,
                        source_report=source_report)

    def _write_owner_map(self, path, vulns):
        """Persist target -> 系统负责人 so the worker can assign host owners."""
        owners = {}
        for vuln in vulns:
            target = (vuln.get("target") or "").strip()
            owner = (vuln.get("owner") or "").strip()
            if target and owner and target not in owners:
                owners[target] = owner
        if not owners:
            self.logger.warning("owner map empty: %d vulns parsed, no (target, owner) pairs "
                                "found — check the owner column header", len(vulns))
            return
        self.logger.info("owner map written: %s", owners)
        try:
            Path(str(path) + ".owners.json").write_text(
                json.dumps(owners, ensure_ascii=False, indent=1),
                encoding="utf-8")
        except OSError:
            self.logger.warning("could not write owner map", exc_info=True)

    @staticmethod
    def _json_list(value):
        if isinstance(value, list):
            return value
        try:
            return json.loads(value or "[]")
        except (TypeError, ValueError):
            return []

    def _add_vulns(self, vulns, append_external_id=False, source_report=""):
        hosts = {}
        for vuln in vulns:
            target = (vuln.get("target") or "unknown").strip()
            if target not in hosts:
                hosts[target] = self.createAndAddHost(
                    name=target, hostnames=[target],
                    description="Imported from DOCX/PDF report")
            host_id = hosts[target]

            desc = vuln.get("desc") or ""
            if append_external_id:
                external_id = str(vuln.get("external_id") or "").strip()
                if external_id and f"序号：{external_id}" not in desc:
                    # Faraday's uix_vulnerability includes md5(description), so
                    # the sequence number makes otherwise-identical rows unique.
                    desc = (desc + f"\n\n序号：{external_id}").strip()
            if source_report and f"原始报告：{source_report}" not in desc:
                desc = (desc + f"\n\n原始报告：{source_report}").strip()
            website = vuln.get("website") or ""
            path = vuln.get("path") or ""
            method = vuln.get("method") or ""
            request = vuln.get("request") or ""
            response = vuln.get("response") or ""
            confirmed = str(vuln.get("confirmed", "False")).lower() in ("true", "1", "yes")
            impact = {
                "confidentiality": str(vuln.get("impact_confidentiality", "False")).lower() == "true",
                "integrity": str(vuln.get("impact_integrity", "False")).lower() == "true",
                "availability": str(vuln.get("impact_availability", "False")).lower() == "true",
                "accountability": str(vuln.get("impact_accountability", "False")).lower() == "true",
            }
            common = dict(
                name=vuln.get("name") or "未命名漏洞",
                desc=desc,
                severity=vuln.get("severity") or "unclassified",
                resolution=vuln.get("resolution") or "",
                data=request or "",
                external_id=vuln.get("external_id") or None,
                confirmed=confirmed,
                status=vuln.get("status") or "open",
                impact=impact,
                cve=self._json_list(vuln.get("cve")),
                cwe=self._json_list(vuln.get("cwe")),
                tags=self._json_list(vuln.get("tags")),
            )
            if path or method or request:
                port = "443" if website.startswith("https://") else "80"
                service_name = "https" if port == "443" else "http"
                service_id = self.createAndAddServiceToHost(
                    host_id, name=service_name, protocol="tcp",
                    ports=port, status="open")
                self.createAndAddVulnWebToService(
                    host_id, service_id,
                    website=website, path=path, request=request,
                    response=response, method=method, **common)
            else:
                self.createAndAddVulnToHost(host_id, **common)


def createPlugin(*args, **kwargs):
    return DocxLLMPlugin(*args, **kwargs)
