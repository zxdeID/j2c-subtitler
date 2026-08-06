const path = require("path");

/**
 * 校验导出字幕 IPC 的来源路径，防止渲染进程被 XSS 后借此复制系统任意文件。
 *
 * 仅允许复制已知后端生成的 SRT 字幕文件（扩展名必须为 .srt）。
 * 这一层是纵深防御：正常流程下 sourcePath 来自后端下发的 *.ja.srt / *.zh-Hans.srt，
 * 即便渲染层被攻破，也无法读取 id_rsa / SAM 等敏感文件。
 *
 * @param {unknown} candidate - 前端传入的待复制路径
 * @returns {string | null} 规范化后的绝对路径，不合法返回 null
 */
function resolveAllowedSource(candidate) {
  if (!candidate || typeof candidate !== "string") {
    return null;
  }
  const resolved = path.resolve(candidate);
  if (resolved.toLowerCase().endsWith(".srt")) {
    return resolved;
  }
  return null;
}

module.exports = { resolveAllowedSource };