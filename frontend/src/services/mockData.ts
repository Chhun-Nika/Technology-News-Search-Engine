import type { ArticleDocument, AnswerSentence } from '../types'

const biasAnalysis = (biasDensity: number, isBalanced: boolean, biasScores: Record<string, number>) =>
  JSON.stringify({ bias_density: biasDensity, is_balanced: isBalanced, bias_scores: biasScores })

export const mockArticles: ArticleDocument[] = [
  {
    doc_id: 'tc_0001', source_row_number: 1, title: 'Rad Power Bikes already has a new CEO',
    content: 'Rad Power Bikes has appointed a new chief executive as the electric bicycle company works to steady its business and reconnect with customers. The leadership change comes as the company navigates a difficult period for the e-bike market and focuses on its next stage of growth.',
    published_at: '2025-03-13T09:00:00Z', url: 'https://techcrunch.com/2025/03/13/rad-power-bikes-already-has-a-new-ceo/', source: 'TechCrunch', word_count: 824, quality_score: 0.91, content_hash: '9ac45c1d2e7f8b1034a6d9c20f51e738',
    bias_analysis: biasAnalysis(0.08, true, { positive: 0.42, negative: 0.36, neutral: 0.22 }),
  },
  {
    doc_id: 'tc_0002', source_row_number: 2, title: 'Dapr graduates to become a CNCF top-level project',
    content: 'The Cloud Native Computing Foundation has promoted Dapr to a top-level project, recognizing its growth and adoption among developers building distributed applications. The project provides APIs for common application patterns including service invocation, state management and pub/sub messaging.',
    published_at: '2025-03-13T07:30:00Z', url: 'https://techcrunch.com/2025/03/13/dapr-graduates-to-become-a-cncf-top-level-project/', source: 'TechCrunch', word_count: 690, quality_score: 0.88, content_hash: 'a1432ea92ef712b0c53d8ef179ba631e',
    bias_analysis: biasAnalysis(0.04, true, { positive: 0.21, negative: 0.12, neutral: 0.67 }),
  },
  {
    doc_id: 'tc_0003', source_row_number: 3, title: 'Wayve CEO shares his key ingredients for scaling an AI startup',
    content: 'Wayve co-founder and CEO Alex Kendall says building an autonomous-driving company requires a long-term approach to research, talent and commercial partnerships. The company is applying end-to-end AI to self-driving technology and has expanded testing with automotive partners.',
    published_at: '2025-03-12T16:20:00Z', url: 'https://techcrunch.com/2025/03/12/wayve-ceo-shares-his-key-ingredients-for-scaling/', source: 'TechCrunch', word_count: 1135, quality_score: 0.94, content_hash: 'ba925b34ce7d91a2fa47d930a6e152bf',
    bias_analysis: biasAnalysis(0.06, true, { positive: 0.31, negative: 0.19, neutral: 0.5 }),
  },
  {
    doc_id: 'tc_0004', source_row_number: 4, title: 'Fitness tracker Whoop faces unhappy customers',
    content: 'Some Whoop customers have raised concerns about subscription changes and product support. The fitness technology company says it is reviewing user feedback while continuing to develop its wearable devices and health tracking features.',
    published_at: '2025-03-11T12:00:00Z', url: 'https://techcrunch.com/2025/03/11/fitness-tracker-whoop-faces-unhappy-customers/', source: 'TechCrunch', word_count: 745, quality_score: 0.86, content_hash: 'ce71ab49d2338c60e8ac14f7250d9b31',
    bias_analysis: biasAnalysis(0.13, false, { positive: 0.16, negative: 0.56, neutral: 0.28 }),
  },
  {
    doc_id: 'tc_0005', source_row_number: 5, title: 'What makes TechCrunch All Stage different from other startup events?',
    content: 'TechCrunch All Stage brings founders and investors together for practical conversations about building companies. The event focuses on early-stage startup challenges, from finding product-market fit to fundraising and hiring.',
    published_at: '2025-03-10T10:15:00Z', url: 'https://techcrunch.com/2025/03/10/what-makes-techcrunch-all-stage-different/', source: 'TechCrunch', word_count: 532, quality_score: 0.83, content_hash: 'd081c54fa02b91e73f66792ac1083d52',
    bias_analysis: biasAnalysis(0.11, false, { positive: 0.61, negative: 0.12, neutral: 0.27 }),
  },
  {
    doc_id: 'tc_0006', source_row_number: 6, title: 'AI cybersecurity startup raises $40 million to find software flaws',
    content: 'A cybersecurity startup using artificial intelligence to identify vulnerabilities in software has raised a new funding round. The company says its tools can help security teams inspect code faster and prioritize potential risks before attackers exploit them.',
    published_at: '2025-03-09T08:40:00Z', url: 'https://techcrunch.com/2025/03/09/ai-cybersecurity-startup-funding/', source: 'TechCrunch', word_count: 901, quality_score: 0.9, content_hash: 'e2a71c5d3bf048e2b09675f64ca8173d',
    bias_analysis: biasAnalysis(0.07, true, { positive: 0.33, negative: 0.28, neutral: 0.39 }),
  },
  {
    doc_id: 'tc_0007', source_row_number: 7, title: 'A new generation of warehouse robots is learning on the job',
    content: 'Robotics companies are using machine learning to help warehouse robots adapt to changing environments. New systems combine cameras, sensors and software models to identify objects and choose actions with less manual programming.',
    published_at: '2025-03-08T14:05:00Z', url: 'https://techcrunch.com/2025/03/08/warehouse-robots-learning-on-the-job/', source: 'TechCrunch', word_count: 776, quality_score: 0.87, content_hash: 'f59d0c1eaa42368bc71d9f504ea261a8',
    bias_analysis: biasAnalysis(0.05, true, { positive: 0.29, negative: 0.15, neutral: 0.56 }),
  },
]

export const mockAnswer: AnswerSentence[] = [
  { text: 'Rad Power Bikes appointed a new CEO as the e-bike company works to steady its business and reconnect with customers.', cite: 'tc_0001' },
  { text: "Wayve's CEO says long-term research, talent, and commercial partnerships are key to scaling its autonomous-driving AI company.", cite: 'tc_0003' },
  { text: 'A cybersecurity startup is applying AI to software vulnerability detection and has raised a new funding round.', cite: 'tc_0006' },
]

export const searchExamples = ['AI startups', 'Cybersecurity', 'Robotics', 'Electric bikes']
export const questionExamples = [
  'How are startups applying AI?',
  'What technology trends appeared this week?',
  'What challenges are tech companies facing?',
]
