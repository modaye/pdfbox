# ADR-007 — 核心引擎许可证分层

- 状态：Accepted（具体依赖版本仍需复核）
- 日期：2026-12-28

## 背景

产品希望自身保持 MIT/Apache 兼容，但原稿将 PyMuPDF 视为默认核心。PyMuPDF/MuPDF 上游提供 AGPLv3 与商业许可路径，不能未经审查就视为宽松许可证。

## 决策

核心候选优先 qpdf、pypdf、pypdfium2 等许可路径更适合的组件；pikepdf/OCRmyPDF 等 MPL 作为受控依赖；PyMuPDF 不进入默认发行包，除非获得适用商业许可或产品明确采用 AGPL 策略。

## 后果

永久涂黑、文本定位、批注等功能需要按实际许可路线设计，不得默认依赖 PyMuPDF API。对 Qt LGPLv3 也要单独完成分发合规审查。
