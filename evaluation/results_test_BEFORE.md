# Evaluation results: test set

Examples: 55
Groups: clear 12, diverse_name 6, existing_placeholder 2, format_variation 11, hard_negative 13, overlap 3, residual 8

## Gold label counts

| PII type       | Count |
| -------------- | ----: |
| ADDRESS        |     5 |
| BANK_ACCOUNT   |     1 |
| CREDIT_CARD    |     1 |
| DATE_OF_BIRTH  |     2 |
| DRIVER_LICENSE |     1 |
| EMAIL_ADDRESS  |     7 |
| EMPLOYEE_ID    |     1 |
| MEDICAL_ID     |     1 |
| NAME           |    17 |
| PASSPORT       |     1 |
| PHONE_NUMBER   |     8 |
| SSN            |     3 |
| STUDENT_ID     |     1 |

| Residual clue type | Count |
| ------------------ | ----: |
| age                |     2 |
| education          |     4 |
| family             |     7 |
| gender             |     1 |
| health             |     4 |
| location           |     6 |
| occupation         |     8 |

## Precision / recall / F1 per PII type (exact span match)

Each cell is precision / recall / F1.

| PII type       |     Stock Presidio |         Rules only |   NER only (spaCy) | TextCloak (rules + NER) |
| -------------- | -----------------: | -----------------: | -----------------: | ----------------------: |
| ADDRESS        | 0.00 / 0.00 / 0.00 | 0.50 / 0.40 / 0.44 | 0.00 / 0.00 / 0.00 |      0.50 / 0.40 / 0.44 |
| BANK_ACCOUNT   | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |      0.00 / 0.00 / 0.00 |
| CREDIT_CARD    | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |      0.00 / 0.00 / 0.00 |
| DATE_OF_BIRTH  | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |      0.00 / 0.00 / 0.00 |
| DRIVER_LICENSE | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |      0.00 / 0.00 / 0.00 |
| EMAIL_ADDRESS  | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 |      1.00 / 1.00 / 1.00 |
| EMPLOYEE_ID    | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |      0.00 / 0.00 / 0.00 |
| MEDICAL_ID     | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |      0.00 / 0.00 / 0.00 |
| NAME           | 0.59 / 0.76 / 0.67 | 0.00 / 0.00 / 0.00 | 0.59 / 0.76 / 0.67 |      0.62 / 0.76 / 0.68 |
| PASSPORT       | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |      0.00 / 0.00 / 0.00 |
| PHONE_NUMBER   | 0.88 / 0.88 / 0.88 | 0.62 / 0.62 / 0.62 | 0.00 / 0.00 / 0.00 |      0.62 / 0.62 / 0.62 |
| SSN            | 0.75 / 1.00 / 0.86 | 0.60 / 1.00 / 0.75 | 0.00 / 0.00 / 0.00 |      0.60 / 1.00 / 0.75 |
| STUDENT_ID     | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |      0.00 / 0.00 / 0.00 |

## Overall (micro average over all PII types)

| Component               | Precision | Recall |   F1 | Wrong masks |
| ----------------------- | --------: | -----: | ---: | ----------: |
| Stock Presidio          |      0.67 |   0.67 | 0.67 |          16 |
| Rules only              |      0.71 |   0.35 | 0.47 |           7 |
| NER only (spaCy)        |      0.59 |   0.27 | 0.37 |           9 |
| TextCloak (rules + NER) |      0.67 |   0.61 | 0.64 |          15 |

## Detected vs. completely masked

A span can be found but only partly hidden (for example a phone number without its extension).

| Component               | Touched | Fully masked | Exact span |
| ----------------------- | ------: | -----------: | ---------: |
| Stock Presidio          |     88% |          78% |        67% |
| Rules only              |     43% |          37% |        35% |
| NER only (spaCy)        |     39% |          33% |        27% |
| TextCloak (rules + NER) |     80% |          69% |        61% |

## TextCloak mistakes, one line each

- t05 missed NAME: `Marcus Bell`
- t05 wrong NAME: `Marcus Bell's`
- t06 missed DATE_OF_BIRTH: `11/02/2001`
- t07 missed PASSPORT: `548213976`
- t07 wrong SSN: `548213976`
- t08 missed CREDIT_CARD: `5500 0000 0000 0004`
- t09 missed STUDENT_ID: `U87654321`
- t10 missed EMPLOYEE_ID: `77341`
- t11 missed MEDICAL_ID: `4471902`
- t12 missed BANK_ACCOUNT: `4400123987`
- t14 missed PHONE_NUMBER: `+1 (352) 555-0123 ext 12`
- t14 wrong PHONE_NUMBER: `(352) 555-0123`
- t17 missed ADDRESS: `1600 n dale mabry hwy, tampa, fl 33607`
- t18 missed ADDRESS: `P.O. Box 5521, Orlando, FL 32802`
- t18 wrong NAME: `P.O. Box`
- t19 missed NAME: `Sam`
- t19 missed PHONE_NUMBER: `+1-813-555-0144`
- t19 wrong NAME: `Reach Sam`
- t19 wrong PHONE_NUMBER: `813-555-0144`
- t20 missed DATE_OF_BIRTH: `July 4th, 1999`
- t21 missed DRIVER_LICENSE: `D512-7731-9920`
- t22 missed PHONE_NUMBER: `+44 7700 900123`
- t23 missed ADDRESS: `Apt 3C, 210 W Kennedy Blvd, Tampa FL 33602`
- t23 wrong ADDRESS: `210 W Kennedy Blvd`
- t31 missed NAME: `Jane Smith`
- t31 wrong NAME: `Jane Smith's`
- t32 missed NAME: `Prof. Alan Turner`
- t32 wrong NAME: `Alan Turner`
- t35 wrong SSN: `482-91-3355`
- t36 wrong PHONE_NUMBER: `8135550123`
- t39 wrong NAME: `Washington Irving`
- t44 wrong ADDRESS: `42 Ocean Drive`
- t45 wrong NAME: `Abraham Lincoln`
- t50 wrong NAME: `Brandon`

## Existing placeholder safety

0 of 2 texts that already contained a placeholder restored correctly.

## Local LLM residual-clue check (Ollama)

Texts with labeled clues: 15
Guesses returned: 13, matching a labeled clue: 11 (precision 0.85)

| Clue type  | Labeled | Found (type + cue) | Cue flagged under any type |
| ---------- | ------: | -----------------: | -------------------------: |
| age        |       2 |                  2 |                          2 |
| education  |       4 |                  0 |                          1 |
| family     |       7 |                  0 |                          0 |
| gender     |       1 |                  0 |                          0 |
| health     |       4 |                  0 |                          1 |
| location   |       6 |                  4 |                          4 |
| occupation |       8 |                  5 |                          5 |
