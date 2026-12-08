# Traceability matrix (NFR-07)

Requirement → design element → implementation module → test cases.
Codex updates the **Test cases** and **Status** columns at the end of every phase with real test names. Status: `Planned` → `Done`.

## Functional requirements

| Req | Description | Design element (PRD) | Module(s) | Test case(s) | Phase | Status |
|---|---|---|---|---|---|---|
| FR-01 | Account management | §6 FR-01, BR-15, §8 | `services/auth_service.py`, `security/passwords.py`, `repositories/user_repo.py`, `app.py` | `test_register_valid_defaults_and_login_round_trip`, `test_register_then_login_sets_session_token` | 2, 6 | Done |
| FR-02 | JWT authentication | §8, BR-16 | `security/jwt_tokens.py`, `security/authorization.py` | `test_jwt_clock_boundaries_enforced`, `test_jwt_required_claim_missing_rejected`, `test_authenticate_deleted_user_invalid_session`, `test_protected_categories_invalid_session_stops_query` | 2 | Done |
| FR-03 | Transaction management | §6 FR-03, BR-01..03 | `services/transaction_service.py`, `repositories/transaction_repo.py`, `domain/money.py` | `test_transaction_service_crud_round_trip_and_timestamps`, `test_transaction_service_list_filters_ordering_and_isolation`, `test_transaction_service_cross_user_isolation_and_unchanged_row` | 1, 3 | Done |
| FR-04 | Category management | §6 FR-04, BR-04, BR-05, §4 composite FK | `services/category_service.py`, `repositories/category_repo.py`, `db/schema.sql` | `test_category_service_valid_lengths_and_trimming_succeed`, `test_category_service_duplicate_case_insensitive_conflict`, `test_category_service_used_blocks_kind_change_and_delete_but_allows_rename`, `test_category_service_foreign_and_missing_id_identical_not_found` | 1, 3 | Done |
| FR-05 | Budget management | §6 FR-05, BR-09 | `services/budget_service.py`, `repositories/budget_repo.py`, `pages/3_Budgets.py` | `test_budget_service_crud_round_trip_and_filtering`, `test_page_without_token_shows_login_prompt_and_no_data` | 4, 6 | Done |
| FR-06 | Financial calculations | BR-07, BR-08 | `domain/periods.py`, `domain/summary_calc.py`, `services/summary_service.py`, `pages/1_Dashboard.py` | `test_summary_service_empty_period_returns_zeros`, `test_summary_service_income_only_expense_only_and_mixed` | 4, 6 | Done |
| FR-07 | Budget monitoring | BR-10, BR-11 | `domain/budget_calc.py`, `services/budget_service.py`, `pages/1_Dashboard.py`, `pages/3_Budgets.py` | `test_budget_status_uses_owned_expenses_and_savings` | 4, 6 | Done |
| FR-08 | Spending analytics | BR-12 | `services/analytics_service.py`, `pages/4_Analytics.py` | `test_analytics_and_export_only_include_authenticated_owner` | 5, 6 | Done |
| FR-09 | Recurring transactions (optional) | BR-14 | `services/recurring_service.py` | _filled by Codex_ | 9 | Planned |
| FR-10 | Multi-user dashboard | §9, §10 | `app.py`, `pages/*`, `ui_helpers/session.py`, `scripts/seed_demo.py` | `test_register_then_login_sets_session_token`, `test_page_without_token_shows_login_prompt_and_no_data`, `test_seed_demo_twice_rebuilds_expected_dataset` | 6, 7 | Done |
| FR-11 | Export and reports | BR-13 | `services/report_service.py`, `pages/4_Analytics.py` | `test_analytics_and_export_only_include_authenticated_owner` | 5, 6 | CSV export done; separate reports page pending |

## Non-functional requirements

| Req | Description | How it is met | Evidence (module / test) | Phase | Status |
|---|---|---|---|---|---|
| NFR-01 | Usability | Defaults, inline validation, confirm delete | `pages/*`, `tests/integration/test_streamlit_app.py` | `test_app_loads_without_exception`, `test_register_then_login_sets_session_token`, `test_page_without_token_shows_login_prompt_and_no_data` | 6 | Done |
| NFR-02 | Maintainability | Layering rules in AGENTS.md §3 | Phase 0 finance package skeleton and shared settings, clock and errors. Unit evidence includes `test_settings_defaults_match_prd`, `test_today_local_calendar_returns_date` and `test_errors_domain_failure_caught_by_base`. | 0–8 | Phase 0 done; final layering audit pending |
| NFR-03 | Modularity | One service per concern | `finance/services/*` | `test_analytics_and_export_only_include_authenticated_owner`, `test_budget_status_uses_owned_expenses_and_savings` | 2–6 | Done |
| NFR-04 | Reliability | Central validation, boundary tests | `test_amount_invalid_rejected`, `test_transaction_date_boundaries_enforced` | 1–4 | Phase 1 validation done; later rules pending |
| NFR-05 | Data integrity | FKs, CHECKs, unique indexes, DB transactions | `test_schema_invalid_row_rejected`, `test_transaction_failure_rolls_back` | 1, 2 | Phase 1 done; registration rollback pending |
| NFR-06 | Portability | README clean-machine steps | `README.md`, fresh-clone audit | 8 | Planned |
| NFR-07 | Traceability | This file | Phase summaries link implementation to test files and local results. | 0–8 | Phases 0–3 and 6–8 documented; phases 4–5 pending |
| NFR-08 | Privacy | `user_id` filters, `NotFoundError`, scoped export | `test_budget_service_cross_user_isolation`, `test_transaction_service_list_filters_ordering_and_isolation`, `test_protected_categories_two_users_isolated`, `test_analytics_and_export_only_include_authenticated_owner` | 1–6 | Done |

## Business rules

| Rule | Module | Test case(s) | Status |
|---|---|---|---|
| BR-01 Amount | `domain/money.py`, `services/transaction_service.py` | `test_amount_valid_round_trips`, `test_amount_invalid_rejected`, `test_transaction_service_invalid_amount_rejected`, `test_transaction_service_amount_boundaries_accepted` | Done |
| BR-02 Dates | `domain/periods.py`, `services/transaction_service.py` | `test_date_invalid_rejected`, `test_transaction_date_boundaries_enforced`, `test_transaction_service_date_boundaries_and_format` | Done |
| BR-03 Type match | `services/transaction_service.py` | `test_transaction_service_type_category_kind_mismatch_rejected` | Done |
| BR-04 Categories | `services/category_service.py`, `repositories/category_repo.py` | `test_category_service_invalid_name_length_raises_validation_error`, `test_category_service_duplicate_case_insensitive_conflict`, `test_category_service_used_blocks_kind_change_and_delete_but_allows_rename`, `test_category_service_delete_unused_succeeds` | Done |
| BR-05 Default categories | `services/auth_service.py` | `test_register_valid_defaults_and_login_round_trip`, `test_registration_category_failure_rolls_back` | Done |
| BR-06 Ownership | all repositories/services | `test_category_service_foreign_and_missing_id_identical_not_found`, `test_transaction_service_cross_user_isolation_and_unchanged_row`, `test_transaction_service_list_filters_ordering_and_isolation`, `test_budget_service_cross_user_isolation`, `test_analytics_and_export_only_include_authenticated_owner` | Done |
| BR-07 Periods | `domain/periods.py` | `test_week_year_rollover_inclusive`, `test_month_february_correct_bounds`, `test_custom_period_single_day_and_reversed_bounds_checked` | Done |
| BR-08 Summary | `domain/summary_calc.py` | `test_summary_service_empty_period_returns_zeros`, `test_summary_service_income_only_expense_only_and_mixed` | Done |
| BR-09 Budgets | `services/budget_service.py` | `test_budget_service_normalizes_weekly_and_monthly_dates`, `test_budget_service_crud_round_trip_and_filtering` | Done |
| BR-10 Utilization | `domain/budget_calc.py`, `services/budget_service.py` | `test_budget_status_uses_owned_expenses_and_savings` | Done |
| BR-11 Savings progress | `domain/budget_calc.py`, `services/budget_service.py` | `test_budget_status_uses_owned_expenses_and_savings` | Done |
| BR-12 Analytics | `services/analytics_service.py` | `test_analytics_and_export_only_include_authenticated_owner` | Done |
| BR-13 Export | `services/report_service.py` | `test_analytics_and_export_only_include_authenticated_owner` | Done |
| BR-15 Accounts | `domain/accounts.py`, `security/passwords.py`, `services/auth_service.py` | `test_identity_username_limits_accepted`, `test_identity_invalid_email_reports_field`, `test_password_byte_limit_enforced`, `test_registration_duplicate_atomic_conflict` | Done |
| BR-16 JWT | `security/jwt_tokens.py` | `test_jwt_issued_claims_match_contract`, `test_jwt_wrong_algorithm_rejected`, `test_jwt_modified_payload_and_wrong_key_rejected`, `test_jwt_invalid_claim_rejected` | Done |
