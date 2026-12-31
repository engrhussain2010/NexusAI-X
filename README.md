# NexusAI-X V3.4 · Cohort 12 Final Hackathon

The X stands for eXploration (scientific discovery), eXecution (automated workflows), eXpertise (specialist agents) and eXtensibility (new research capabilities).

## Run in three steps

1. Extract the whole ZIP. Keep app.py, figures.py, manuscript.py, evidence.py, monitor.py, graph.py, practice.py, workflow/index.html, research.py, analysis_net.py, literature.py, sources.py, canvas/index.html and NexusAI-X_Demo.mp4 together in their existing structure.
2. From that folder, use a clean Python 3.12 environment. Run the commands below.
3. Open the local address printed by Streamlit. Select **Run local eight-agent exercise** or **Literature network → Explore 12 example papers**. Both work without credentials.

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

For Streamlit Community Cloud, copy the extracted files into your GitHub repository and set app.py as the entry point. Keep the canvas folder and video in the repository. Use the app's Secrets settings for the entries shown in secrets.example.toml. For local development put private values in .streamlit/secrets.toml. Never commit actual credentials. The bundled .gitignore excludes that file.

## Research assistant

Configure GROQ_API_KEY or both CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN. Groq prefers openai/gpt-oss-120b when listed. Provider terms, quotas, charges and model availability depend on your account. Use the sidebar connection test and review consent before uploading. The ten-question feature can send excerpts on upload once consent is enabled. Disable automatic questions before uploading if you want to conserve quota. Only upload material you have permission to process.

## Try an agent

In step 02 choose **Custom Agents** and check the specialists you want. Their example cards appear under **Test questions for selected agents**. The supervisor, reviewer and writer remain available because they coordinate every run.

- **Use question** copies a question into the editable objective. Scroll back to the objective and adjust the wording, data and settings for your own task. Copying text does not load sample data. The AI planner can select different tools depending on the question.
- **Test locally** runs just that example using a fixed plan with the supporting roles. The research sample uses a built-in worksheet excerpt, the regression sample uses four synthetic pairs, and other examples have explicit numeric inputs. The example run does not send data to a model or reuse uploads. The separate upload questionnaire, if enabled, can still call the configured provider on upload.
- **Run local eight-agent exercise** demonstrates all roles. Remove uploads before selecting it. Check the diagram and table as each step executes. Once the result is ready, click a circular node or focus it and press Enter to see its details.

## Review your own paper

1. Upload one or more text-based PDFs. Add a CSV if you want numerical analysis. Automatic questionnaires are optional and start off.
2. In step 02, enter an objective such as “Compare the equations, experimental conditions, results and limitations with related work. Cite page numbers and identify missing simulation inputs.”
3. Choose **Comprehensive Research** to involve all eight roles. Leave academic evidence mode on for Crossref search. Enter a short, non-sensitive literature query. Review provider consent and click **Run NexusAI-X** for AI synthesis.
4. For a local screening pass instead, leave consent off, keep the automatic questionnaire off and choose **Analyze locally without AI**. This uses the PDF and explicit calculations, with no remote literature search or model synthesis. Streamlit uploads still reach the host server.
5. Open **Specialist evidence** to check passages. The app screens a bounded sample of text for mathematical, engineering, quantitative and modelling terms. Absence of a match in the sample does not establish absence in the paper. Check the typeset original, including tables and figures. Supply values manually for calculations. There is no OCR or automatic digitization of figures.

## Execution modes

- **Intelligent Auto** selects applicable tools for the objective.
- **Custom Agents** lets you choose among five specialists. Planning, review and reporting remain active. Select Literature Scholar for PDF evidence or literature search. These controls govern the main workflow. The upload questionnaire and the literature workspace are separate.
- **Comprehensive Research** invokes every role. The specialist can compute, inspect available evidence or identify missing inputs. No calculation is required for a purely textual review.

Open **Optional calculations** to specify a symbolic expression, ideal RC circuit or discharge test, CSV columns, or exponential decay or logistic growth parameters. The RC time constant can drive the decay simulation. Linear regression requires at least three finite pairs, two distinct numeric columns and a varying predictor. Verify assumptions and units before interpreting any model. Explicit inputs override AI choices for that role.

## Reading the directed workflow graph

Nodes represent software roles. Arrows come from the run log. Dashed blue means assignment, teal means passage sharing, purple means numerical transfer, green means review and orange indicates a corrective pass. A short pulse marks each newly recorded handoff. Fast tasks may finish before every pulse is visible. The network visualizes software orchestration. Multiple transfers of the same kind are combined. The table shows latest status and actual execution order, including skipped roles. Roles can run sequentially. Expand the transition history to download SVG and CSV.

## Eight-agent workflow

Open **How the eight agents work together** below the four workflow cards. The left diagram shows the role structure. The right table and execution order show the actual route. On narrow screens, scroll below the diagram for the same table. Expand the transition history to inspect individual calls.

| Role | Responsibility |
|---|---|
| Principal Investigator | Plan and delegate up to six AI-planned tool calls plus explicit inputs and consider one corrective pass. |
| Literature Scholar | Retrieve passages from a PDF and search Crossref. |
| Mathematical Analyst | Evaluate symbolic expressions, derivatives, integrals and supported equations. |
| Engineering Specialist | Calculate ideal RC time constants and specific capacitance. |
| Data Analyst | Summarize numerical columns and plot observations. |
| Simulation Scientist | Solve a first-order exponential decay equation and plot its trajectory. |
| Scientific Reviewer | Check output consistency, evidence limits and DOI metadata. |
| Scientific Writer | Assemble the response for review and export. |

These are coordinated software roles sharing a model and scientific tools. A task may skip specialists. Color and text show execution status. Green records completed work. Amber means evidence needs inspection. The live views share an event log. They update together even when underlying calls run sequentially.

The local exercise runs all eight roles with a fixed plan and no provider. A worksheet describes an ideal 1 kΩ resistor and a 500 µF capacitor. Their time constant is 0.5 s. The simulation uses the computed decay rate and the analyst summarizes 101 simulated samples. Document interpretation and descriptive statistics receive partial checks. For arbitrary tasks use the configured AI provider. The engineering tools cover the listed calculations only and cannot certify standards compliance.

Example objective — Compare recent methods for thermal management in electronics. Identify the measurement conditions and limitations. Flag any details missing from the available evidence.

Choose **Explore these papers in the literature network** from assistant results to reuse the Crossref records. Download assistant reports before changing uploads. Word and slides specify Times New Roman. For Times New Roman PDF output configure NEXUS_TNR_REGULAR and NEXUS_TNR_BOLD as paths to licensed fonts. Otherwise PDF uses Times-Roman.

## Literature network

Confirm the title or DOI extracted from the first PDF page. Correct it before enabling online search. Only the displayed query, identifiers and follow-up titles are used for scholarly retrieval. OpenAlex and Semantic Scholar support OPENALEX_API_KEY and S2_API_KEY. Configure these when access requires them. Crossref and PubMed are additional choices. If a provider is unavailable, deselect it and retry. The optional cluster interpretation requires separate AI consent. It uses up to 20 papers and can miss topics.

The orange ring marks the reference. Selecting a node highlights its neighbors. Hover on a link for evidence and use the relationship table for citation direction. Scroll to zoom, drag the background to pan or drag an individual paper. Expansion uses the selected title and, where possible, OpenAlex citing works. Expansion resets filters so new records are visible. Reset restores the layout. Full screen depends on browser permission.

Solid links encode source-recorded direct citations. Dashed links use common references or citing papers. Dotted links are inferred from text and a small method vocabulary. TF–IDF and latent semantic analysis approximate similarity. Group names use common terms in each Louvain community. AI interpretations appear separately and cannot add graph records. DOI matching takes priority, followed by provider identifiers or compatible normalized titles, years and authors. Version differences can remain. Counts come from a single named provider per record. Missing counts remain unknown.

Parallel requests share a 30-minute data cache. The workspace keeps up to 300 papers and analyzes up to 1,800 strongest qualifying edges. The results are a sample. Newest-first compares years within the returned set. Findings and limitations are matched abstract excerpts. Confirm them against full texts. A weak connection or missing abstract cannot establish a research gap. The offline example uses arXiv titles and preprint years only.

## Exports and checks

PNG and SVG download from the map. Select PDF on the map and then Download graph PDF below it. Download the edge evidence and publication table to keep paper numbers traceable. CSV and Excel comparison files cover the chosen latest papers. Publication metadata, BibTeX, RIS and literature reports cover the filtered selection. Reference manager imports may require checking author names and record types. Word and PDF reports are generated on demand. The final section plays and downloads the 96-second captioned walkthrough.

Run `python -m unittest -v` for offline checks. Before presenting, search a known DOI, compare the linked title against the original record, check the API quota and try expanding the selected node. Use the offline example if a service throttles requests. The local tests do not certify live provider availability or scientific validity.

## V3.3 research workflow

For an upgrade, replace the application files from this archive, including evidence.py and requirements.txt. Keep the Streamlit entry point at app.py. Leave real secrets in the deployment settings. The assistant and the literature network remain separate views.

### Try it locally

1. In Research assistant, upload two text PDFs in step 01. Use up to eight files, each no more than 15 MB and 100 pages, with combined limits of 40 MB and 300 pages. Use OCR before upload for image scans. Text extraction reads the first 18,000 characters per page. Identical file bytes are counted once.
2. Ask “Compare antenna gain, frequency and ECC across the papers. Cite each page and identify missing measurement conditions.” Adapt this question to the research field. Keep Literature Scholar enabled.
3. Choose **Analyze locally without AI** for extractive analysis, or enable consent and use the AI run button for model synthesis. A local run does not call the provider. Keep automatic questionnaires off for a fully local session. When enabled, questionnaires can send a separate request per file on upload.
4. In the Evidence dashboard, inspect passages. D2 p. 3 means physical PDF page 3 of the second distinct upload. Check the original source before quoting. The optional JSON audit contains text and the question. Treat it as research data.
5. Choose a discipline in Literature comparison. Enter the proposed contribution for a local similarity screen. Download the comparison as CSV, Excel, Word or LaTeX. The TeX fragment uses longtable and booktabs. Select publication figures to edit labels, color and resolution. Prepare reports at the bottom of the page.
6. Download reports before changing inputs or ending the session. The dashboard, report and JSON audit supplement one another.

### Interpretation and limits

The PDF retriever ranks overlapping chunks by TF–IDF cosine similarity. It reserves a passage per document and adds relevant passages up to ten in total. Zero-score fallback passages require review. The writer receives up to 720 characters per selected passage, along with tool evidence. A separate check matches bracketed document and page IDs against retrieved passages. This cannot prove a claim, catch every unsupported sentence or assess peer review.

The comparison shows first matching sentences or excerpts from uploaded text and available Crossref abstracts. Titles, numbers and terms may refer to other studies. PDF rows use filenames. Crossref rows are sorted by year. The same study may appear in both sources. Missing terms describe coverage of this sample. Research gaps are prompts to investigate. Similarity uses up to 25,000 candidate sentences and returns up to five sources. It cannot establish priority or originality.

Automatic correction retries only temporary Crossref search or DOI service failures, up to two further passes. Verified lookups are reused. The orange return path appears only after a retry. Inspect history for earlier attempts. Rate limits, mismatched titles, unsupported claims, failed equations and missing inputs require manual review. Correct the input or verify the source before rerunning. A green check applies only to the listed operations.

PNG figure export supports 300, 600 and 1200 dpi. SVG and PDF preserve vector elements. CSV plots use finite pairs in file order. Very large datasets and high-resolution files may require substantial memory on shared hosts.

## V3.4 publication tools

Upload the full extracted project with figures.py, manuscript.py, the workflow and canvas folders, and requirements.txt. Keep app.py as the entry point. Do not commit production credentials.

The main workflow board persists across controls and downloads during the Streamlit session. The interactive inspector below the board is optional. Starting a new run replaces the last run. Loading different files invalidates the previous report. Refreshing the browser can start a new session.

### Paired scientific plots

Upload a CSV with numeric columns, choose Analyze locally without AI or run the assistant and go to Publication figures. Select the X and Y variables for each panel. Set axis labels, units, symbols, color, line style, legend and optional logarithmic scale. The style controls apply font size, line width and grid to both panels. If Times New Roman is unavailable, the displayed substitute is used. Default smoothing is off. Smoothing applies in row order and does not account for uneven sampling. Grey points retain the raw observations. Export the pair in PNG, SVG or PDF. Use 300 or 600 dpi on memory-limited hosts. SVG and PDF are preferable for vector line work.

### Manuscript introduction

1. Use Literature Scholar with published PDFs or enable academic retrieval. At the end of the results, choose Conference paper or Journal paper. Choose the built-in draft or upload the venue's official Word DOCX and map its paragraph styles. The DOCX option imports page geometry from the final section and paragraph styles only. Check headers, author blocks, numbering and formatting against the venue instructions.
2. Enter a title and aim. Select up to 12 sources in first-citation order. Verify the evidence and reference for each source. For uploaded PDFs, enter the full reference or look up a DOI. Lookup sends that identifier to Crossref. Check that it matches the PDF. For metadata-only results add relevant source excerpts or deselect them.
3. Enable provider consent and select Generate literature review to draft from the selected excerpts. You can also type or edit a draft offline. Reusing the Generate button replaces your edits. Changing the selected sources changes the draft. Check your evidence again after editing references. Download both formats before another run.
4. Use [1], [2] in first-use order, one bracket per citation. The app checks numbering and exact duplicate entries. It cannot validate all claims, authorship or publication eligibility. Inspect all original articles. This is an introduction and references, not a complete submission or systematic review.
5. Download the DOCX and the Overleaf ZIP separately. In Overleaf create a project from the ZIP and compile main.tex twice. IEEEtran is supplied by TeX Live. The bibliography is in references.tex. Use the exact class required by your venue if it differs. Use XeLaTeX for Unicode where necessary. Check scientific symbols, convert equations to math mode and fill author details before submission.
