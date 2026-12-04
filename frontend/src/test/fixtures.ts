import type {
  HealthResponse,
  ParseResponse,
  RunDetail,
  RunsResponse,
  SamplesResponse,
} from "@/types/api";

/**
 * Contract-shaped fixtures used only by tests and local UI verification.
 * They are not imported by any production page and are never shipped.
 */

export const healthFixture: HealthResponse = {
  status: "ok",
  database: "connected",
  llm_available: false,
  providers: [
    { provider: "crossref", enabled: true, configured: true },
    { provider: "openalex", enabled: true, configured: true },
    { provider: "arxiv", enabled: true, configured: true },
    { provider: "semantic_scholar", enabled: false, configured: false },
  ],
};

export const samplesFixture: SamplesResponse = {
  sets: [
    {
      id: "set_1_valid",
      name: "Set 1 - Valid",
      description: "Genuine references with accurate submitted metadata.",
      raw_text:
        "Vaswani, A., Shazeer, N., Parmar, N., et al. (2017). Attention Is All You Need. Advances in Neural Information Processing Systems.",
    },
  ],
};

export const emptyRunsFixture: RunsResponse = {
  dashboard: {
    total_runs: 0,
    total_references: 0,
    verified_match: 0,
    metadata_mismatch: 0,
    incomplete: 0,
    unresolved: 0,
    conflicting_records: 0,
    retraction_alerts: 0,
  },
  runs: [],
};

export const runDetailFixture: RunDetail = {
  run_id: "run_test",
  label: "Transformer bibliography test",
  created_at: "2025-03-12T09:00:00Z",
  completed_at: "2025-03-12T09:00:04Z",
  input_mode: "raw_list",
  use_llm_extraction: false,
  providers_used: ["crossref", "openalex", "arxiv"],
  processing_time_ms: 4321,
  stats: {
    total: 2,
    verified_match: 1,
    metadata_mismatch: 0,
    incomplete: 0,
    unresolved: 1,
    conflicting_records: 0,
    retraction_alerts: 1,
  },
  run_status: "completed",
  references: [
    {
      ref_id: "ref_1",
      index: 1,
      raw_text:
        "Vaswani, A., Shazeer, N., Parmar, N., et al. (2017). Attention Is All You Need. Advances in Neural Information Processing Systems.",
      parsed: {
        raw_text:
          "Vaswani, A., Shazeer, N., Parmar, N., et al. (2017). Attention Is All You Need. Advances in Neural Information Processing Systems.",
        title: "Attention Is All You Need",
        authors: ["Ashish Vaswani", "Noam Shazeer", "Niki Parmar"],
        year: 2017,
        venue: "Advances in Neural Information Processing Systems",
        doi: null,
        arxiv_id: "1706.03762",
        publication_type: "proceedings-article",
        extraction_method: "deterministic",
        extraction_warnings: [],
      },
      status: "verified_match",
      resolution_reason: "strong_identity_match",
      match_strength: "high",
      match_score: 94,
      flags: ["retraction_notice", "preprint_vs_published"],
      explanation:
        "A strong identity match was found in Crossref and OpenAlex. The title, year and authors are compatible with the selected record. The matching record carries a retraction notice, which is reported separately from the identity result.",
      field_diffs: [
        {
          field: "title",
          submitted: "Attention Is All You Need",
          verified: "Attention is all you need",
          similarity: 99,
          state: "match",
          reason: "Titles are identical after case and punctuation normalization.",
        },
        {
          field: "authors",
          submitted: "Ashish Vaswani, Noam Shazeer, Niki Parmar, et al.",
          verified: "Ashish Vaswani, Noam Shazeer, Niki Parmar, Jakob Uszkoreit",
          similarity: 86,
          state: "partial",
          reason: "The submitted list abbreviates the remaining authors with et al.",
        },
        {
          field: "year",
          submitted: "2017",
          verified: "2017",
          similarity: 100,
          state: "match",
          reason: "Years agree.",
        },
        {
          field: "venue",
          submitted: "Advances in Neural Information Processing Systems",
          verified: "Neural Information Processing Systems",
          similarity: 78,
          state: "partial",
          reason: "Venue names are compatible abbreviations.",
        },
        {
          field: "doi",
          submitted: null,
          verified: "10.5555/3295222.3295349",
          similarity: null,
          state: "missing_in_input",
          reason: "The submitted citation omits the DOI held by the record.",
        },
      ],
      selected_candidate: {
        candidate_id: "candidate_crossref_1",
        provider: "crossref",
        source_record_id: "10.5555/3295222.3295349",
        title: "Attention is all you need",
        authors: [
          "Ashish Vaswani",
          "Noam Shazeer",
          "Niki Parmar",
          "Jakob Uszkoreit",
        ],
        year: 2017,
        venue: "Neural Information Processing Systems",
        doi: "10.5555/3295222.3295349",
        arxiv_id: "1706.03762",
        publication_type: "proceedings-article",
        url: "https://example.org/crossref/record",
        match_score: 94,
        is_retracted: true,
        update_notice: "Retraction published 2024-06-01.",
        retrieved_at: "2025-03-12T09:00:02Z",
      },
      alternate_candidates: [
        {
          candidate_id: "candidate_openalex_1",
          provider: "openalex",
          source_record_id: "W2963403868",
          title: "Attention Is All You Need",
          authors: ["Ashish Vaswani", "Noam Shazeer", "Niki Parmar"],
          year: 2017,
          venue: "Neural Information Processing Systems",
          doi: null,
          arxiv_id: "1706.03762",
          publication_type: "preprint",
          url: "https://example.org/openalex/record",
          match_score: 91,
          is_retracted: null,
          update_notice: null,
          retrieved_at: "2025-03-12T09:00:03Z",
        },
      ],
      corrected_citations: {
        apa: "Vaswani, A., Shazeer, N., Parmar, N., & Uszkoreit, J. (2017). Attention is all you need. In Advances in Neural Information Processing Systems.",
        ieee: "A. Vaswani, N. Shazeer, N. Parmar, and J. Uszkoreit, \u201cAttention is all you need,\u201d in Advances in Neural Information Processing Systems, 2017.",
        bibtex:
          "@inproceedings{vaswani2017attention,\n  title={Attention is all you need},\n  author={Vaswani, Ashish and Shazeer, Noam and Parmar, Niki and Uszkoreit, Jakob},\n  booktitle={Advances in Neural Information Processing Systems},\n  year={2017}\n}",
      },
      provider_traces: [
        {
          provider: "crossref",
          status: "ok",
          latency_ms: 412,
          cached: false,
          http_status: 200,
          query_summary: "query.title=Attention Is All You Need&query.author=Vaswani",
          error_message: null,
          retrieved_count: 1,
        },
        {
          provider: "openalex",
          status: "no_match",
          latency_ms: 380,
          cached: true,
          http_status: 200,
          query_summary: "search=Attention Is All You Need",
          error_message: null,
          retrieved_count: 0,
        },
        {
          provider: "arxiv",
          status: "timeout",
          latency_ms: 8000,
          cached: false,
          http_status: null,
          query_summary: "id_list=1706.03762",
          error_message: "Request exceeded the 8 second provider timeout.",
          retrieved_count: 0,
        },
        {
          provider: "semantic_scholar",
          status: "skipped",
          latency_ms: 0,
          cached: false,
          http_status: null,
          query_summary: "",
          error_message: null,
          retrieved_count: 0,
        },
      ],
      human_reviewed: false,
      human_note: null,
      selected_candidate_id: "candidate_crossref_1",
    },
    {
      ref_id: "ref_2",
      index: 2,
      raw_text: "Doe, J. (2024). A Completely Unverifiable Title About Nothing. Journal of Missing Records.",
      parsed: {
        raw_text:
          "Doe, J. (2024). A Completely Unverifiable Title About Nothing. Journal of Missing Records.",
        title: "A Completely Unverifiable Title About Nothing",
        authors: ["J. Doe"],
        year: 2024,
        venue: "Journal of Missing Records",
        doi: null,
        arxiv_id: null,
        publication_type: "journal-article",
        extraction_method: "deterministic",
        extraction_warnings: [],
      },
      status: "unresolved",
      resolution_reason: "no_candidate_match",
      match_strength: "insufficient_evidence",
      match_score: null,
      flags: ["missing_doi"],
      explanation:
        "No candidate record met the identity evidence threshold in the sources checked. This does not prove that the work does not exist.",
      field_diffs: [],
      selected_candidate: null,
      alternate_candidates: [],
      corrected_citations: null,
      provider_traces: [
        {
          provider: "crossref",
          status: "no_match",
          latency_ms: 612,
          cached: false,
          http_status: 200,
          query_summary: "query.title=A Completely Unverifiable Title About Nothing",
          error_message: null,
          retrieved_count: 0,
        },
        {
          provider: "openalex",
          status: "no_match",
          latency_ms: 504,
          cached: false,
          http_status: 200,
          query_summary: "search=A Completely Unverifiable Title About Nothing",
          error_message: null,
          retrieved_count: 0,
        },
        {
          provider: "arxiv",
          status: "skipped",
          latency_ms: 0,
          cached: false,
          http_status: null,
          query_summary: "",
          error_message: null,
          retrieved_count: 0,
        },
      ],
      human_reviewed: false,
      human_note: null,
      selected_candidate_id: null,
    },
  ],
};

export const runsFixture: RunsResponse = {
  dashboard: {
    total_runs: 1,
    total_references: 2,
    verified_match: 1,
    metadata_mismatch: 0,
    incomplete: 0,
    unresolved: 1,
    conflicting_records: 0,
    retraction_alerts: 1,
  },
  runs: [
    {
      run_id: "run_test",
      label: "Transformer bibliography test",
      created_at: "2025-03-12T09:00:00Z",
      completed_at: "2025-03-12T09:00:04Z",
      input_mode: "raw_list",
      use_llm_extraction: false,
      providers_used: ["crossref", "openalex", "arxiv"],
      processing_time_ms: 4321,
      stats: runDetailFixture.stats,
      run_status: "completed",
    },
  ],
};

export const parseFixture: ParseResponse = {
  count: 1,
  parsed_citations: [
    {
      raw_text:
        "Vaswani, A., Shazeer, N., Parmar, N., et al. (2017). Attention Is All You Need. Advances in Neural Information Processing Systems.",
      title: "Attention Is All You Need",
      authors: ["Ashish Vaswani", "Noam Shazeer", "Niki Parmar"],
      year: 2017,
      venue: "Advances in Neural Information Processing Systems",
      doi: null,
      arxiv_id: "1706.03762",
      publication_type: "proceedings-article",
      extraction_method: "deterministic",
      extraction_warnings: [],
    },
  ],
  warnings: [],
};
