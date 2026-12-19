"""Run with: python -m pytest tests"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from checks import analyse  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

CASES = {
"Genuine company recruiter": ("sarah.k@hebbia.com","Hebbia","","Hi Syed, thanks for applying to the Solutions Engineer (Middle East) role. I'd like to set up a 30-minute intro call next week to talk about your background and the team. Could you share a few times that work for you? Best, Sarah, Talent team, Hebbia"),
"Genuine agency recruiter": ("hannah.lowe@wavetalent.com","Wave Talent","","Hi Syed, I came across your profile and I'm working on a Forward Deployed Engineer role in Dubai with an enterprise software client. Salary is AED 40,000-60,000 per month depending on experience. The interview process is 2-3 stages. Would you be open to a quick call this week? Please send your latest CV."),
"Genuine, Gmail sender": ("ahmed.cafe.owner@gmail.com","","","Hello, we saw your design portfolio and would like you to redesign the menu and website for our cafe in Al Barsha. Could we meet on Tuesday to discuss scope and budget?"),
"Genuine, company subdomain": ("talent@careers.taqa.com","TAQA","","Thank you for applying to the Data Engineer role. Your application is under review and we will contact you to arrange interviews."),
"Scam: fee + WhatsApp": ("hr.emiratesjobs2026@gmail.com","Emirates","","Congratulations! You have been selected for the position of Customer Service Agent at Emirates with salary AED 15,000 per month. No interview required. To process your work visa, pay the refundable visa processing fee of AED 1,200 and send a copy of your passport and Emirates ID. Contact our HR on WhatsApp +971 50 000 0000 urgently within 24 hours."),
"Scam: data entry": ("recruitment@global-staffing-hub.net","","","We are hiring data entry assistants to work from home. Earn $500 per week, no experience needed, high school is enough. Please send your bank account details for salary setup and start immediately."),
"Scam: look-alike domain": ("careers@taqa-group-recruitment.com","TAQA","","Dear candidate, you have been shortlisted for Senior Engineer at TAQA. Kindly send your passport copy and pay the medical fee to receive your offer letter."),
"Scam: the real TAQA email": ("████@globalcarehire.org","TAQA","Calix, AZSM Enterprises, Guhyata",(ROOT / 'examples' / 'taqa_scam.txt').read_text()),
}


@pytest.mark.parametrize("name", list(CASES))
def test_verdict(name):
    sender, company, mine, body = CASES[name]
    expected = "green" if name.startswith("Genuine") else "red"
    assert analyse(body, sender, company, mine).level == expected
