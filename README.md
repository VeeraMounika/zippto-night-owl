# Zippto Night Owl

Are late-night orders (00:00-04:00 IST) making or losing money?

**Losing: Rs -21.52 per night order**, against Rs 97.17 in the day. Free delivery raised night orders
by 14.85%, but the effect was gone by week 8.

- Dashboard: _add your Streamlit link_
- Report with CFO memo: [08_reports/report.pdf](08_reports/report.pdf)
- 12 answers with code: [07_output/answer_table.csv](07_output/answer_table.csv)

## Run
```bash
pip install -r requirements.txt
python run.py --dashboard
```

## Folders
| Folder | Contents |
|---|---|
| 01_data | raw and processed data |
| 02_scripts | inspect, clean, build final table |
| 03_analysis | 12 questions, unit economics, experiment |
| 04_dashboard | Streamlit app |
| 05_bonus | day-order check and forecast |
| 06_docs | process and schema diagrams |
| 07_output | result tables |
| 08_reports | report |

![process](06_docs/process_diagram.png)
![schema](06_docs/schema_diagram.png)

Built with AI assistance (Claude); see section 7 of the report.
