# Information Web Retrieval Analytics — Final Project Proposal

## Document details

- **Project:** Technology News Search Engine
- **Course:** Information Web Retrieval Analytics
- **Lecturers:** Korat Natt, Sim Daro
- **Group:** Group 04, SE Group 01
- **Prepared by:**
  - Chhun Nika (IDTB 100060)
  - Kon Sotheara (IDTB 100068)

## 1. Problem

Technology-related information is published across many different websites, making it difficult for users to search for and discover relevant articles from multiple sources in one place.

The project aims to develop a specialized Information Retrieval (IR) system that collects, indexes, and retrieves technology and innovation news articles from different online publishers. Users will be able to search with keywords and retrieve ranked results based on relevance.

### Target users

- Students and researchers interested in technology and innovation.
- Developers and IT professionals who want to follow technology trends.
- General readers interested in emerging technologies and digital developments.

## 2. Corpus

The team plans to collect English-language technology and innovation news articles from multiple international news websites.

### Main topics

- **Artificial Intelligence and Machine Learning:** AI developments, generative AI, machine learning applications, and AI research.
- **Software and Computing:** Software development, programming, cloud computing, computer hardware, and operating systems.
- **Cybersecurity and Data Privacy:** Cyberattacks, information security, data protection, and online privacy.
- **Technology Startups and Innovation:** Technology startups, new products, startup funding, and technological innovation.
- **Digital Economy and Fintech:** Digital banking, online payments, financial technology, e-commerce, and digital business.
- **Emerging Technologies:** Quantum computing, robotics, automation, the Internet of Things (IoT), and other developing technologies.

### Potential data sources

The team is considering these news websites as potential data sources:

- BBC Technology
- TechCrunch

The final sources have not yet been confirmed. The team will investigate RSS feed availability, website access policies, and article extraction possibilities before selecting sources. Additional sources may be considered if necessary.

### Expected dataset

- Approximately 1,000–2,000 articles.
- English language only.
- Multiple technology-related topics.
- Articles collected from selected international news sources.

The planned fields are article title, content, publication date, source name, and original URL. The team plans to collect these using RSS feeds and permitted web-page extraction. Articles will be cleaned, normalized, and checked for duplicates before indexing.

## 3. Team roles

The two team members will have primary ownership of separate areas while supporting and reviewing each other's work.

### Member 1 — Data Collection and Indexing

- Develop the web crawler and collect news articles.
- Record article source information and original URLs.
- Clean and preprocess text and remove duplicates.
- Build the inverted index.
- Receive assistance and review from Member 2 to ensure data quality and correct implementation.

### Member 2 — Retrieval, Evaluation, and Application

- Implement Boolean retrieval, TF-IDF, cosine similarity, and BM25.
- Prepare test queries and relevance labels.
- Evaluate retrieval performance.
- Develop the search interface.
- Receive assistance and review from Member 1 to ensure proper integration with the collected corpus and indexing system.

### Shared responsibilities

Both members will collaborate on:

- Reviewing, checking, and providing feedback on each other's work.
- System integration and testing.
- Reviewing retrieval results and discussing experimental findings.
- Project documentation and presentation preparation.
- Understanding and explaining the complete system during the final defense.

Although each member has primary responsibilities, both will actively support one another to ensure the quality and successful completion of the project.

## 4. Risks and mitigation

### 4.1 Data source selection and accessibility

**Risk:** The team has not finalized whether to use an existing public dataset or collect articles through web crawling. Existing datasets may lack important information such as original article URLs, publisher names, or complete article content. Some websites may restrict automated crawling or provide limited access to articles.

**Mitigation:** Evaluate available datasets on platforms such as Kaggle and Hugging Face, checking their content, metadata, and suitability. If an appropriate dataset cannot be found, consider developing a Python crawler to collect articles from accessible and permitted news websites.

### 4.2 Corpus size and quality

**Risk:** The selected dataset or collected articles may not contain enough relevant technology news. Data may also include irrelevant documents, incomplete content, or duplicates.

**Mitigation:** Identify multiple potential data sources, apply topic filtering, validate article content, and implement duplicate detection to maintain corpus quality.

### 4.3 Inconsistent data formats and article structures

**Risk:** Existing datasets from different sources may have varying data formats and metadata. Different news websites may also have different HTML structures, making article extraction challenging.

**Mitigation:** Standardize collected data into a consistent format with fields such as title, content, publication date, source, and URL. If web crawling is used, develop source-specific extraction rules and validate the extracted information.

### 4.4 Time and workload management

**Risk:** With only two team members, completing data preparation, indexing, retrieval algorithms, evaluation, and application development within the project timeline may be challenging.

**Mitigation:** Divide responsibilities into two main areas, develop components independently where possible, and integrate them incrementally. Start with a small working dataset to test the system before expanding the corpus.
