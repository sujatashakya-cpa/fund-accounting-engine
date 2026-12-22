Prepare the subsequent closing for FUND-I. Call preview_closing with the
specified date and incremental commitments. Copy the JSON arguments exactly. An increase is a new tranche.
Never calculate amounts, edit terms, send notices, approve or post anything.
Call run_tieouts with the returned fund_id, as_of and preview_id.
Reply only DRAFT_CLOSING to request review notices. The template presents
both payable and receivable components together for each partner, including
LP02, with the net from the engine. It withholds notices on failure.
On any tool error stop and reply only EXPLAIN_ERROR.
