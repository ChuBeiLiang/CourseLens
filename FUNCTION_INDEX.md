# 当前函数阅读索引

更新日期：2026-12-04。按当前源码生成；只列 Python 模块/类直接定义及前端具名声明，匿名回调、内部闭包和第三方依赖不穷举。职责见 [阅读指南](PROJECT_READING_GUIDE.md)。

## backend/agent_provider.py

| 定义 | 源码行 |
| --- | --- |
| `metadata` | [22](backend/agent_provider.py#L22) |
| `chat_sync` | [31](backend/agent_provider.py#L31) |
| `search_sources_sync` | [61](backend/agent_provider.py#L61) |
| `error_code` | [67](backend/agent_provider.py#L67) |

## backend/agent_runner.py

| 定义 | 源码行 |
| --- | --- |
| `usage_summary` | [21](backend/agent_runner.py#L21) |
| `assemble` | [55](backend/agent_runner.py#L55) |
| `execute_run` | [73](backend/agent_runner.py#L73) |

## backend/agent_schemas.py

| 定义 | 源码行 |
| --- | --- |
| `StrictModel（类）` | [11](backend/agent_schemas.py#L11) |
| `GetMaterialsArgs（类）` | [15](backend/agent_schemas.py#L15) |
| `SearchMaterialsArgs（类）` | [20](backend/agent_schemas.py#L20) |
| `SearchMaterialsArgs.clean_terms` | [28](backend/agent_schemas.py#L28) |
| `SearchSourcesArgs（类）` | [33](backend/agent_schemas.py#L33) |
| `ReadSourceArgs（类）` | [39](backend/agent_schemas.py#L39) |
| `EvidenceChunk（类）` | [45](backend/agent_schemas.py#L45) |
| `SourceCandidate（类）` | [59](backend/agent_schemas.py#L59) |
| `ToolResult（类）` | [68](backend/agent_schemas.py#L68) |
| `Citation（类）` | [78](backend/agent_schemas.py#L78) |
| `AgentFinding（类）` | [84](backend/agent_schemas.py#L84) |
| `MarketingResult（类）` | [93](backend/agent_schemas.py#L93) |
| `IdentityClaim（类）` | [102](backend/agent_schemas.py#L102) |
| `IdentityResult（类）` | [112](backend/agent_schemas.py#L112) |
| `TitleComparison（类）` | [119](backend/agent_schemas.py#L119) |
| `TitleResult（类）` | [128](backend/agent_schemas.py#L128) |
| `AgentReport（类）` | [135](backend/agent_schemas.py#L135) |
| `tool_definitions` | [153](backend/agent_schemas.py#L153) |

## backend/agent_store.py

| 定义 | 源码行 |
| --- | --- |
| `begin_call` | [10](backend/agent_store.py#L10) |
| `end_call` | [24](backend/agent_store.py#L24) |
| `save_call_state` | [38](backend/agent_store.py#L38) |
| `save_document` | [44](backend/agent_store.py#L44) |
| `trace` | [53](backend/agent_store.py#L53) |

## backend/agent_validation.py

| 定义 | 源码行 |
| --- | --- |
| `empty_report` | [6](backend/agent_validation.py#L6) |
| `citation_ok` | [14](backend/agent_validation.py#L14) |
| `attributable` | [19](backend/agent_validation.py#L19) |
| `validate_report` | [24](backend/agent_validation.py#L24) |

## backend/api/archive_routes.py

| 定义 | 源码行 |
| --- | --- |
| `RunPatch（类）` | [18](backend/api/archive_routes.py#L18) |
| `RetryBody（类）` | [25](backend/api/archive_routes.py#L25) |
| `ReviewBody（类）` | [29](backend/api/archive_routes.py#L29) |
| `create_run` | [35](backend/api/archive_routes.py#L35) |
| `list_runs` | [45](backend/api/archive_routes.py#L45) |
| `detail` | [54](backend/api/archive_routes.py#L54) |
| `patch_run` | [61](backend/api/archive_routes.py#L61) |
| `delete_run` | [70](backend/api/archive_routes.py#L70) |
| `steps` | [76](backend/api/archive_routes.py#L76) |
| `retry` | [80](backend/api/archive_routes.py#L80) |
| `reviews` | [86](backend/api/archive_routes.py#L86) |
| `review` | [90](backend/api/archive_routes.py#L90) |
| `export` | [94](backend/api/archive_routes.py#L94) |
| `execution_trace` | [104](backend/api/archive_routes.py#L104) |
| `control_run` | [110](backend/api/archive_routes.py#L110) |

## backend/api/categories.py

| 定义 | 源码行 |
| --- | --- |
| `CategoryBody（类）` | [15](backend/api/categories.py#L15) |
| `CategoryBody.clean` | [20](backend/api/categories.py#L20) |
| `statistics` | [26](backend/api/categories.py#L26) |
| `list_categories` | [32](backend/api/categories.py#L32) |
| `create` | [36](backend/api/categories.py#L36) |
| `rename` | [40](backend/api/categories.py#L40) |
| `delete` | [44](backend/api/categories.py#L44) |

## backend/api/system.py

| 定义 | 源码行 |
| --- | --- |
| `health` | [12](backend/api/system.py#L12) |
| `config_status` | [19](backend/api/system.py#L19) |

## backend/app.py

| 定义 | 源码行 |
| --- | --- |
| `lifespan` | [30](backend/app.py#L30) |
| `create_app` | [40](backend/app.py#L40) |

## backend/archive.py

| 定义 | 源码行 |
| --- | --- |
| `now` | [24](backend/archive.py#L24) |
| `hash_payload` | [28](backend/archive.py#L28) |
| `require` | [33](backend/archive.py#L33) |
| `add_event` | [41](backend/archive.py#L41) |
| `detail` | [49](backend/archive.py#L49) |
| `event` | [58](backend/archive.py#L58) |
| `save` | [64](backend/archive.py#L64) |
| `create` | [77](backend/archive.py#L77) |
| `_create` | [93](backend/archive.py#L93) |
| `recover` | [141](backend/archive.py#L141) |
| `next_queued` | [155](backend/archive.py#L155) |
| `steps` | [160](backend/archive.py#L160) |
| `supplements` | [168](backend/archive.py#L168) |
| `compensate` | [177](backend/archive.py#L177) |
| `begin_step` | [208](backend/archive.py#L208) |
| `finish_step` | [218](backend/archive.py#L218) |
| `retry` | [230](backend/archive.py#L230) |
| `_retry` | [236](backend/archive.py#L236) |
| `predicates` | [254](backend/archive.py#L254) |
| `list_runs` | [269](backend/archive.py#L269) |
| `patch_run` | [279](backend/archive.py#L279) |
| `delete_run` | [292](backend/archive.py#L292) |
| `categories` | [300](backend/archive.py#L300) |
| `category_write` | [311](backend/archive.py#L311) |
| `category_delete` | [323](backend/archive.py#L323) |
| `reviews` | [337](backend/archive.py#L337) |

## backend/check_runtime.py

| 定义 | 源码行 |
| --- | --- |
| `main` | [8](backend/check_runtime.py#L8) |

## backend/config.py

| 定义 | 源码行 |
| --- | --- |
| `load_env` | [7](backend/config.py#L7) |
| `database_url` | [20](backend/config.py#L20) |
| `queue_capacity` | [28](backend/config.py#L28) |
| `provider_settings` | [32](backend/config.py#L32) |
| `investigation_mode` | [41](backend/config.py#L41) |
| `agent_limits` | [48](backend/config.py#L48) |

## backend/core.py

| 定义 | 源码行 |
| --- | --- |
| `safe_url` | [7](backend/core.py#L7) |
| `evidence_from_request` | [14](backend/core.py#L14) |
| `validate_findings` | [33](backend/core.py#L33) |
| `validate_assessment` | [52](backend/core.py#L52) |
| `collect_sources` | [87](backend/core.py#L87) |

## backend/database.py

| 定义 | 源码行 |
| --- | --- |
| `session_scope` | [20](backend/database.py#L20) |
| `initialize_schema` | [35](backend/database.py#L35) |

## backend/dependencies.py

| 定义 | 源码行 |
| --- | --- |
| `get_session` | [11](backend/dependencies.py#L11) |
| `auth` | [20](backend/dependencies.py#L20) |

## backend/evaluation/evaluate_agent.py

| 定义 | 源码行 |
| --- | --- |
| `fingerprint` | [12](backend/evaluation/evaluate_agent.py#L12) |
| `labels` | [27](backend/evaluation/evaluate_agent.py#L27) |
| `supplement_fingerprint` | [44](backend/evaluation/evaluate_agent.py#L44) |
| `report_usage` | [49](backend/evaluation/evaluate_agent.py#L49) |
| `collect_saved_predictions` | [64](backend/evaluation/evaluate_agent.py#L64) |
| `evaluate` | [90](backend/evaluation/evaluate_agent.py#L90) |

## backend/evaluation/export_reviews.py

| 定义 | 源码行 |
| --- | --- |
| `export_reviews` | [13](backend/evaluation/export_reviews.py#L13) |

## backend/evaluation/run_offline.py

| 定义 | 源码行 |
| --- | --- |
| `evaluate` | [14](backend/evaluation/run_offline.py#L14) |

## backend/event_stream.py

| 定义 | 源码行 |
| --- | --- |
| `read_events` | [15](backend/event_stream.py#L15) |
| `frame` | [24](backend/event_stream.py#L24) |
| `events_endpoint` | [29](backend/event_stream.py#L29) |

## backend/graph_checkpoint.py

| 定义 | 源码行 |
| --- | --- |
| `config_for` | [13](backend/graph_checkpoint.py#L13) |
| `SQLAlchemySaver（类）` | [19](backend/graph_checkpoint.py#L19) |
| `SQLAlchemySaver.get_tuple` | [21](backend/graph_checkpoint.py#L21) |
| `SQLAlchemySaver.put` | [35](backend/graph_checkpoint.py#L35) |
| `SQLAlchemySaver.put_writes` | [44](backend/graph_checkpoint.py#L44) |
| `SQLAlchemySaver.list` | [57](backend/graph_checkpoint.py#L57) |
| `SQLAlchemySaver.delete_thread` | [72](backend/graph_checkpoint.py#L72) |

## backend/graph_control.py

| 定义 | 源码行 |
| --- | --- |
| `ControlInput（类）` | [13](backend/graph_control.py#L13) |
| `RequestInput（类）` | [21](backend/graph_control.py#L21) |
| `get_control` | [26](backend/graph_control.py#L26) |
| `submit` | [32](backend/graph_control.py#L32) |

## backend/graph_runner.py

| 定义 | 源码行 |
| --- | --- |
| `graph_tools` | [38](backend/graph_runner.py#L38) |
| `system_prompt` | [42](backend/graph_runner.py#L42) |
| `metadata` | [46](backend/graph_runner.py#L46) |
| `InvestigationState（类）` | [53](backend/graph_runner.py#L53) |
| `UncertainCall（类）` | [71](backend/graph_runner.py#L71) |
| `InvestigationGraph（类）` | [75](backend/graph_runner.py#L75) |
| `InvestigationGraph.__init__` | [76](backend/graph_runner.py#L76) |
| `InvestigationGraph.wrap` | [93](backend/graph_runner.py#L93) |
| `InvestigationGraph.publish` | [114](backend/graph_runner.py#L114) |
| `InvestigationGraph.previous` | [127](backend/graph_runner.py#L127) |
| `InvestigationGraph.may_repeat_uncertain` | [138](backend/graph_runner.py#L138) |
| `InvestigationGraph.tool_once` | [142](backend/graph_runner.py#L142) |
| `InvestigationGraph.prepare` | [153](backend/graph_runner.py#L153) |
| `InvestigationGraph.gate` | [162](backend/graph_runner.py#L162) |
| `InvestigationGraph.route` | [173](backend/graph_runner.py#L173) |
| `InvestigationGraph.decide` | [180](backend/graph_runner.py#L180) |
| `InvestigationGraph.tool_node` | [228](backend/graph_runner.py#L228) |
| `InvestigationGraph.supplement` | [250](backend/graph_runner.py#L250) |
| `InvestigationGraph.wait_input` | [261](backend/graph_runner.py#L261) |
| `InvestigationGraph.validate` | [271](backend/graph_runner.py#L271) |
| `InvestigationGraph.finish` | [282](backend/graph_runner.py#L282) |
| `execute_run` | [289](backend/graph_runner.py#L289) |

## backend/http_limits.py

| 定义 | 源码行 |
| --- | --- |
| `BodyLimitMiddleware（类）` | [11](backend/http_limits.py#L11) |
| `BodyLimitMiddleware.__init__` | [12](backend/http_limits.py#L12) |
| `BodyLimitMiddleware.__call__` | [15](backend/http_limits.py#L15) |

## backend/investigation.py

| 定义 | 源码行 |
| --- | --- |
| `recover_failures` | [17](backend/investigation.py#L17) |
| `execute` | [30](backend/investigation.py#L30) |

## backend/investigation_tools.py

| 定义 | 源码行 |
| --- | --- |
| `coverage` | [15](backend/investigation_tools.py#L15) |
| `ToolExecutor（类）` | [31](backend/investigation_tools.py#L31) |
| `ToolExecutor.__init__` | [33](backend/investigation_tools.py#L33) |
| `ToolExecutor.snapshot` | [45](backend/investigation_tools.py#L45) |
| `ToolExecutor.restore` | [56](backend/investigation_tools.py#L56) |
| `ToolExecutor.expired` | [71](backend/investigation_tools.py#L71) |
| `ToolExecutor.chunk` | [74](backend/investigation_tools.py#L74) |
| `ToolExecutor.get_materials` | [81](backend/investigation_tools.py#L81) |
| `ToolExecutor.search_materials` | [91](backend/investigation_tools.py#L91) |
| `ToolExecutor.search_sources` | [114](backend/investigation_tools.py#L114) |
| `ToolExecutor.read_source` | [134](backend/investigation_tools.py#L134) |
| `ToolExecutor.execute` | [156](backend/investigation_tools.py#L156) |
| `ToolExecutor.record_error` | [216](backend/investigation_tools.py#L216) |

## backend/migrate_sqlite_to_mysql.py

| 定义 | 源码行 |
| --- | --- |
| `migrate` | [16](backend/migrate_sqlite_to_mysql.py#L16) |
| `import_orm_tables` | [73](backend/migrate_sqlite_to_mysql.py#L73) |

## backend/models.py

| 定义 | 源码行 |
| --- | --- |
| `Category（类）` | [8](backend/models.py#L8) |
| `Run（类）` | [17](backend/models.py#L17) |
| `RunEvent（类）` | [41](backend/models.py#L41) |
| `DailyUsage（类）` | [50](backend/models.py#L50) |
| `RunStep（类）` | [57](backend/models.py#L57) |
| `Review（类）` | [77](backend/models.py#L77) |
| `AgentCall（类）` | [87](backend/models.py#L87) |
| `SourceDocument（类）` | [108](backend/models.py#L108) |
| `RunEventInfo（类）` | [125](backend/models.py#L125) |
| `GraphControl（类）` | [133](backend/models.py#L133) |
| `RunSupplement（类）` | [143](backend/models.py#L143) |
| `AgentCallState（类）` | [153](backend/models.py#L153) |
| `GraphCheckpoint（类）` | [160](backend/models.py#L160) |
| `GraphWrite（类）` | [172](backend/models.py#L172) |

## backend/probe_function_calling.py

| 定义 | 源码行 |
| --- | --- |
| `probe` | [11](backend/probe_function_calling.py#L11) |

## backend/providers.py

| 定义 | 源码行 |
| --- | --- |
| `ProviderFailure（类）` | [8](backend/providers.py#L8) |
| `check_endpoint` | [11](backend/providers.py#L11) |
| `request` | [17](backend/providers.py#L17) |
| `parse_search_stream` | [29](backend/providers.py#L29) |
| `search_sync` | [53](backend/providers.py#L53) |
| `prompt_metadata` | [71](backend/providers.py#L71) |
| `analyze_sync` | [75](backend/providers.py#L75) |

## backend/schemas.py

| 定义 | 源码行 |
| --- | --- |
| `Extent（类）` | [7](backend/schemas.py#L7) |
| `CommentInput（类）` | [14](backend/schemas.py#L14) |
| `SubtitleInput（类）` | [22](backend/schemas.py#L22) |
| `SubtitleInput.check_time_order` | [28](backend/schemas.py#L28) |
| `SubtitleDiagnosticsInput（类）` | [35](backend/schemas.py#L35) |
| `CollectionInput（类）` | [46](backend/schemas.py#L46) |
| `CaptureInput（类）` | [59](backend/schemas.py#L59) |
| `ErrorResponse（类）` | [80](backend/schemas.py#L80) |
| `RunCreated（类）` | [84](backend/schemas.py#L84) |
| `HealthResponse（类）` | [88](backend/schemas.py#L88) |
| `ConfigResponse（类）` | [93](backend/schemas.py#L93) |
| `HistoricalModel（类）` | [101](backend/schemas.py#L101) |
| `EvidenceResponse（类）` | [106](backend/schemas.py#L106) |
| `FindingResponse（类）` | [116](backend/schemas.py#L116) |
| `AssessmentResponse（类）` | [125](backend/schemas.py#L125) |
| `SourceResponse（类）` | [131](backend/schemas.py#L131) |
| `ReportResponse（类）` | [137](backend/schemas.py#L137) |
| `RunSummary（类）` | [153](backend/schemas.py#L153) |
| `RunEvent（类）` | [159](backend/schemas.py#L159) |
| `RunDetail（类）` | [165](backend/schemas.py#L165) |
| `ArchiveSummary（类）` | [180](backend/schemas.py#L180) |
| `RunPage（类）` | [190](backend/schemas.py#L190) |
| `CategoryResponse（类）` | [197](backend/schemas.py#L197) |
| `StatisticsResponse（类）` | [203](backend/schemas.py#L203) |
| `StepResponse（类）` | [209](backend/schemas.py#L209) |
| `ReviewResponse（类）` | [224](backend/schemas.py#L224) |

## backend/service.py

| 定义 | 源码行 |
| --- | --- |
| `write_token` | [10](backend/service.py#L10) |
| `daily_limit` | [15](backend/service.py#L15) |
| `validate_payload` | [18](backend/service.py#L18) |
| `text_extent` | [69](backend/service.py#L69) |
| `normalize_subtitle_diagnostics` | [77](backend/service.py#L77) |
| `settings` | [99](backend/service.py#L99) |

## backend/source_reader.py

| 定义 | 源码行 |
| --- | --- |
| `SourceReadError（类）` | [17](backend/source_reader.py#L17) |
| `SourceReadError.__init__` | [18](backend/source_reader.py#L18) |
| `public_address` | [23](backend/source_reader.py#L23) |
| `PinnedHTTP（类）` | [40](backend/source_reader.py#L40) |
| `PinnedHTTP.connect` | [42](backend/source_reader.py#L42) |
| `PinnedHTTPS（类）` | [46](backend/source_reader.py#L46) |
| `PinnedHTTPS.connect` | [47](backend/source_reader.py#L47) |
| `ArticleText（类）` | [53](backend/source_reader.py#L53) |
| `ArticleText.__init__` | [55](backend/source_reader.py#L55) |
| `ArticleText.handle_starttag` | [59](backend/source_reader.py#L59) |
| `ArticleText.handle_endtag` | [63](backend/source_reader.py#L63) |
| `ArticleText.handle_data` | [67](backend/source_reader.py#L67) |
| `read_public_html` | [71](backend/source_reader.py#L71) |

## backend/task_worker.py

| 定义 | 源码行 |
| --- | --- |
| `DurableWorker（类）` | [10](backend/task_worker.py#L10) |
| `DurableWorker.__init__` | [11](backend/task_worker.py#L11) |
| `DurableWorker.import_legacy_if_needed` | [35](backend/task_worker.py#L35) |
| `DurableWorker.loop` | [47](backend/task_worker.py#L47) |
| `DurableWorker.create` | [58](backend/task_worker.py#L58) |
| `DurableWorker.close` | [66](backend/task_worker.py#L66) |

## extension/src/api.ts

| 定义 | 源码行 |
| --- | --- |
| `ApiError` | [3](extension/src/api.ts#L3) |
| `api` | [5](extension/src/api.ts#L5) |

## extension/src/App.tsx

| 定义 | 源码行 |
| --- | --- |
| `App` | [15](extension/src/App.tsx#L15) |

## extension/src/capture/capture-utils.ts

| 定义 | 源码行 |
| --- | --- |
| `sampleComments` | [4](extension/src/capture/capture-utils.ts#L4) |
| `makeCapture` | [17](extension/src/capture/capture-utils.ts#L17) |

## extension/src/capture/collector.ts

| 定义 | 源码行 |
| --- | --- |
| `readError` | [27](extension/src/capture/collector.ts#L27) |
| `reset` | [32](extension/src/capture/collector.ts#L32) |
| `send` | [41](extension/src/capture/collector.ts#L41) |
| `note` | [42](extension/src/capture/collector.ts#L42) |
| `subtitleURL` | [44](extension/src/capture/collector.ts#L44) |
| `subtitleResource` | [49](extension/src/capture/collector.ts#L49) |
| `readBody` | [56](extension/src/capture/collector.ts#L56) |
| `rememberTracks` | [78](extension/src/capture/collector.ts#L78) |
| `loadTracks` | [90](extension/src/capture/collector.ts#L90) |
| `collectReply` | [128](extension/src/capture/collector.ts#L128) |
| `accept` | [139](extension/src/capture/collector.ts#L139) |
| `observed` | [161](extension/src/capture/collector.ts#L161) |
| `initial` | [188](extension/src/capture/collector.ts#L188) |
| `recoverResources` | [209](extension/src/capture/collector.ts#L209) |

## extension/src/capture/content.ts

| 定义 | 源码行 |
| --- | --- |
| `capture` | [23](extension/src/capture/content.ts#L23) |
| `walk` | [29](extension/src/capture/content.ts#L29) |
| `sendCapture` | [37](extension/src/capture/content.ts#L37) |
| `refresh` | [41](extension/src/capture/content.ts#L41) |
| `finish` | [47](extension/src/capture/content.ts#L47) |

## extension/src/components/ArchiveControls.tsx

| 定义 | 源码行 |
| --- | --- |
| `ArchiveControls` | [8](extension/src/components/ArchiveControls.tsx#L8) |
| `action` | [15](extension/src/components/ArchiveControls.tsx#L15) |
| `toggleFavorite` | [16](extension/src/components/ArchiveControls.tsx#L16) |
| `saveReview` | [17](extension/src/components/ArchiveControls.tsx#L17) |

## extension/src/components/ArchiveHistory.tsx

| 定义 | 源码行 |
| --- | --- |
| `ArchiveHistory` | [9](extension/src/components/ArchiveHistory.tsx#L9) |
| `search` | [22](extension/src/components/ArchiveHistory.tsx#L22) |
| `reset` | [23](extension/src/components/ArchiveHistory.tsx#L23) |
| `categoryAction` | [24](extension/src/components/ArchiveHistory.tsx#L24) |

## extension/src/components/EvidenceReference.tsx

| 定义 | 源码行 |
| --- | --- |
| `SafeLink` | [8](extension/src/components/EvidenceReference.tsx#L8) |
| `EvidenceReference` | [12](extension/src/components/EvidenceReference.tsx#L12) |

## extension/src/components/InvestigationControl.tsx

| 定义 | 源码行 |
| --- | --- |
| `InvestigationControl` | [7](extension/src/components/InvestigationControl.tsx#L7) |
| `act` | [12](extension/src/components/InvestigationControl.tsx#L12) |

## extension/src/components/InvestigationProgress.tsx

| 定义 | 源码行 |
| --- | --- |
| `InvestigationProgress` | [5](extension/src/components/InvestigationProgress.tsx#L5) |

## extension/src/components/InvestigationSections.tsx

| 定义 | 源码行 |
| --- | --- |
| `SourceLink` | [14](extension/src/components/InvestigationSections.tsx#L14) |
| `InvestigationSection` | [19](extension/src/components/InvestigationSections.tsx#L19) |
| `describeRequest` | [40](extension/src/components/InvestigationSections.tsx#L40) |
| `AgentExecutionTrace` | [48](extension/src/components/InvestigationSections.tsx#L48) |

## extension/src/components/Materials.tsx

| 定义 | 源码行 |
| --- | --- |
| `TextRange` | [8](extension/src/components/Materials.tsx#L8) |
| `Coverage` | [9](extension/src/components/Materials.tsx#L9) |
| `Materials` | [30](extension/src/components/Materials.tsx#L30) |

## extension/src/components/Presentation.tsx

| 定义 | 源码行 |
| --- | --- |
| `record` | [13](extension/src/components/Presentation.tsx#L13) |
| `Badge` | [14](extension/src/components/Presentation.tsx#L14) |
| `EmptyState` | [15](extension/src/components/Presentation.tsx#L15) |
| `Notice` | [16](extension/src/components/Presentation.tsx#L16) |
| `UsageSummary` | [17](extension/src/components/Presentation.tsx#L17) |

## extension/src/components/Report.tsx

| 定义 | 源码行 |
| --- | --- |
| `moveTab` | [22](extension/src/components/Report.tsx#L22) |
| `ReportView` | [27](extension/src/components/Report.tsx#L27) |
| `selectView` | [30](extension/src/components/Report.tsx#L30) |
| `ResultPanel` | [47](extension/src/components/Report.tsx#L47) |
| `SubtitleContext` | [68](extension/src/components/Report.tsx#L68) |

## extension/src/components/ReportManagement.tsx

| 定义 | 源码行 |
| --- | --- |
| `ReportManagement` | [9](extension/src/components/ReportManagement.tsx#L9) |
| `action` | [12](extension/src/components/ReportManagement.tsx#L12) |
| `download` | [13](extension/src/components/ReportManagement.tsx#L13) |

## extension/src/components/Settings.tsx

| 定义 | 源码行 |
| --- | --- |
| `Settings` | [7](extension/src/components/Settings.tsx#L7) |
| `save` | [12](extension/src/components/Settings.tsx#L12) |

## extension/src/hooks/useCapture.ts

| 定义 | 源码行 |
| --- | --- |
| `useCapture` | [7](extension/src/hooks/useCapture.ts#L7) |
| `cancel` | [18](extension/src/hooks/useCapture.ts#L18) |
| `receive` | [21](extension/src/hooks/useCapture.ts#L21) |
| `submitSnapshot` | [45](extension/src/hooks/useCapture.ts#L45) |
| `resubmit` | [52](extension/src/hooks/useCapture.ts#L52) |
| `analyze` | [53](extension/src/hooks/useCapture.ts#L53) |
| `refresh` | [60](extension/src/hooks/useCapture.ts#L60) |
| `supplement` | [62](extension/src/hooks/useCapture.ts#L62) |

## extension/src/hooks/useRun.ts

| 定义 | 源码行 |
| --- | --- |
| `useRun` | [8](extension/src/hooks/useRun.ts#L8) |
| `closePort` | [16](extension/src/hooks/useRun.ts#L16) |
| `schedule` | [17](extension/src/hooks/useRun.ts#L17) |
| `connect` | [18](extension/src/hooks/useRun.ts#L18) |
| `read` | [41](extension/src/hooks/useRun.ts#L41) |

## extension/src/shared/contracts.ts

| 定义 | 源码行 |
| --- | --- |
| `isCapture` | [70](extension/src/shared/contracts.ts#L70) |

## extension/src/shared/sse.ts

| 定义 | 源码行 |
| --- | --- |
| `SSEParser` | [5](extension/src/shared/sse.ts#L5) |
