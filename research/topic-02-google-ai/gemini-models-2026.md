# Gemini Models Overview (2026)

## Current Model Status
*Last Updated: 2026-04-21 UTC*

## Gemini 3 Series (Latest Generation)

### Gemini 3.1 Pro
- **Status**: Preview (March 2026)
- **Description**: Advanced intelligence, complex problem-solving skills, and powerful agentic and vibe coding capabilities
- **Use Case**: Most advanced reasoning and multimodal tasks

### Gemini 3 Flash
- **Status**: Preview
- **Description**: Frontier-class performance rivaling larger models at a fraction of the cost
- **Use Case**: Cost-effective high-performance tasks

### Gemini 3.1 Flash-Lite
- **Status**: Preview
- **Description**: Frontier-class performance rivaling larger models at a fraction of the cost
- **Use Case**: Budget-friendly production workloads

### Gemini 3.1 Flash Live
- **Status**: New Preview
- **Description**: High-quality, low-latency Live API model for real-time dialogue and voice-first AI applications

### Gemini 3.1 Flash TTS
- **Status**: New Preview
- **Description**: Powerful, low-latency speech generation

## Gemini 2.5 Series

### Gemini 2.5 Pro
- **Description**: Most advanced model for complex tasks, featuring deep reasoning and coding capabilities
- **Context Window**: Up to 1 million tokens (confirmed from previous research)

### Gemini 2.5 Flash
- **Description**: Best price-performance model for low-latency, high-volume tasks that require reasoning

### Gemini 2.5 Flash-Lite
- **Description**: Fastest and most budget-friendly multimodal model in the 2.5 family

## Key Features for Email Applications

### Long Context Capability
- **1 Million Token Context Window** (Gemini 2.5 Pro)
- Can process entire email threads, attachments (PDFs, images), and conversation history
- Enables comprehensive email summarization across extended conversations
- Supports analyzing entire mailbox history for patterns and insights

### Document Understanding
- Process up to 1000 pages of PDF files with full multimodal understanding
- Supports text-based file types
- Perfect for email attachments and thread analysis

### Tool and Agent Models
1. **Gemini Deep Research Preview**: Agentic model for multi-step research across hundreds of sources
2. **Gemini Deep Research Max Preview**: Maximum comprehensiveness for automated context gathering

### Specialized Task Models
- **Gemini Embedding 2 Preview**: Multimodal embedding for RAG systems
- **Computer Use Preview**: Can see digital screens and perform UI actions

## Model Version Patterns

### Stable
- Points to a specific stable model that usually doesn't change
- **Example**: `gemini-2.5-flash`
- **Recommendation**: Use for production email applications

### Preview
- Preview models for production with billing enabled
- May have restrictive rate limits
- **Example**: `gemini-2.5-flash-preview-09-2025`

### Latest
- Points to latest release (can change)
- 2-week notice provided before version swap
- **Example**: `gemini-flash-latest`

### Experimental
- Not suitable for production
- Subject to change without notice
- More restrictive rate limits

## Deprecation Notice (Important)
- **Gemini 3 Pro Preview**: Deprecated, shut down March 9, 2026
- **Gemini 2.0 Flash/Flash-Lite**: Deprecated
- **Action Required**: Migrate to Gemini 3.1 Pro Preview for continuity

## Source
- **URL**: https://ai.google.dev/gemini-api/docs/models
- **Authority**: Tier 1 (Official Google Documentation)
- **Last Updated**: 2026-04-21 UTC
