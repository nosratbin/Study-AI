"""Opportunities checked against their official pages, seeded as verified.

Every entry here was read on its official page on the date in its `source_note`, which also says what the page
showed. An entry whose page left something important open (who may enter, for example) is seeded `unverified`:
students don't see it, and it waits in the admin's review queue with a note saying what to confirm. Only facts stated on those pages are used; dates that were not announced are left as `deadline=None`
(rolling / not announced) and the description says so. Re-check before each academic cycle: admins can edit these in
the Opportunity Hub admin, and any edit sends them back to review.

Seeding is idempotent and never overwrites an admin's edits: an entry is only created if no opportunity with the same
official URL exists.
"""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Opportunity
from app.models.enums import OpportunityCategory as C
from app.models.enums import VerificationStatus

CHECKED = datetime(2026, 11, 19, tzinfo=UTC)
CHECKED_DEC = datetime(2026, 12, 24, tzinfo=UTC)

OPPORTUNITIES: list[dict] = [
    {
        "title": "Bangladesh Mathematical Olympiad: Ganit Utsav 2027",
        "category": C.national_competition, "provider": "Bangladesh Mathematical Olympiad Committee",
        "description": "The national maths olympiad for school and college students. Registration for Ganit Utsav 2027 is "
                       "open on the official site. The festival season usually runs from December to February, with "
                       "regional rounds leading to the national round and selection for the International Mathematical "
                       "Olympiad. Check the site for your regional venue and dates.",
        "eligibility": "School and college students up to Class XII.",
        "education_levels": ["school", "college"],
        "official_url": "https://matholympiad.org.bd/register",
        "tags": ["maths", "mathematics", "logic", "algorithms"],
        "source_note": "matholympiad.org.bd/home, checked 2026-11-19: banner says Ganit Utsav 2027 registration has "
                       "started; eligibility up to Class XII. No closing date stated.",
    },
    {
        "title": "Bangladesh AI Olympiad 2027 (route to IOAI 2027, Singapore)",
        "category": C.ai_olympiad, "provider": "Bangladesh Open Source Network (BdOSN)",
        "description": "The national AI olympiad, run by BdOSN with IIT, University of Dhaka as knowledge partner. It "
                       "selects Bangladesh's teams for the International Olympiad in AI (IOAI 2027, Singapore, 4–10 July "
                       "2027) and the International AI Olympiad. The official site says registration for the 2027 cycle "
                       "opens soon, with an IOAI selection round planned for March 2027 (tentative). The AI Quiz is free.",
        "eligibility": "Students from Class 6 to Class 12 or equivalent, all streams including madrasa, and polytechnic "
                       "students up to the 4th semester.",
        "education_levels": ["school", "college"],
        "official_url": "https://bdaio.org/olympiad/participate",
        "tags": ["ai-basics", "ai-fundamentals", "machine-learning", "python"],
        "source_note": "bdaio.org, checked 2026-11-19: 'Registration for the 2027 cycle opens soon'; eligibility Class 6–12; "
                       "AI Quiz free; season dates marked tentative. ioai-official.org: IOAI 2027 in Singapore, 4–10 July 2027.",
    },
    {
        "title": "Google Summer of Code (open-source contributor programme)",
        "category": C.internship, "provider": "Google",
        "description": "A paid, remote programme where new contributors spend the summer working on an open-source project "
                       "with mentors from the project. Dates for 2027 have not been announced yet. In 2026, contributor "
                       "applications ran from 16 to 31 March, after organisations were announced. Start now by choosing "
                       "an organisation and making small contributions to its code.",
        "eligibility": "See the official rules for age and open-source experience requirements before applying.",
        "education_levels": ["university"],
        "official_url": "https://summerofcode.withgoogle.com/",
        "tags": ["python", "programming", "open-source", "git"],
        "source_note": "developers.google.com/open-source/gsoc/timeline, checked 2026-11-19: only the 2026 timeline is "
                       "published (contributor applications 16–31 March 2026); page notes the timeline shifts each year.",
    },
    {
        "title": "Erasmus Mundus Joint Master's scholarships (2027 intake)",
        "category": C.study_abroad, "provider": "European Commission (EACEA)",
        "description": "Fully integrated master's programmes run by consortia of universities in several countries, many "
                       "of them in AI, data science and computer science. Many programmes offer Erasmus Mundus "
                       "scholarships for outstanding students; some do not. Most programmes take applications between "
                       "October and January for courses starting the next academic year, and each sets its own deadline, "
                       "so check the programme's own website.",
        "eligibility": "Master's-level applicants from any country, usually with a completed bachelor's degree. Each "
                       "programme sets its own entry and language requirements.",
        "education_levels": ["university"],
        "official_url": "https://www.eacea.ec.europa.eu/scholarships/erasmus-mundus-catalogue_en",
        "tags": ["machine-learning", "deep-learning", "data-science", "research"],
        "source_note": "EACEA Erasmus Mundus catalogue, checked 2026-11-19: 'Master's level students from all over the "
                       "world can apply'; most programmes take applications October–January; deadlines per programme.",
    },
    {
        "title": "Stipendium Hungaricum Scholarship 2027/2028 (study in Hungary)",
        "category": C.study_abroad, "provider": "Tempus Public Foundation, Hungary",
        "description": "Hungary's state scholarship for bachelor's, one-tier master's, master's and doctoral study. It "
                       "covers tuition, gives a monthly stipend, a free dormitory place or a contribution to rent, and "
                       "medical insurance. The call says the money does not cover every living cost, so plan for some of "
                       "your own. You apply online and must also be nominated by Bangladesh's Sending Partner, the "
                       "Secondary and Higher Education Division of the Ministry of Education, so follow its notices too. "
                       "Applying is free, and the call advises against using agencies.",
        "eligibility": "Bangladeshi citizens. Bangladesh is a listed Sending Partner for "
                       "full-time bachelor's, master's and doctoral study. Applicants born after 31 August 2009 are not "
                       "eligible (except for dance programmes). Each programme sets its own entry and language rules.",
        "education_levels": ["college", "university"],
        "official_url": "https://apply.stipendiumhungaricum.hu/",
        "deadline": datetime(2027, 2, 1, 13, 0, tzinfo=UTC),  # 2 p.m. CET
        "tags": ["machine-learning", "data-science", "programming", "research"],
        "checked": CHECKED_DEC,
        "source_note": "apply.stipendiumhungaricum.hu and its 2027/2028 calls for applications (PDF), checked 2026-12-24: "
                       "deadline 1 February 2027, 2 p.m. CET (extended, notice of 22 Dec 2026); People's Republic of "
                       "Bangladesh listed as a Sending Partner in both calls; nomination list due by 28 February 2027.",
    },
    {
        "title": "CERN Summer Student Programme 2027 (Geneva)",
        "category": C.internship, "provider": "CERN",
        "description": "Two months at CERN in Geneva working in a research or engineering team, with lectures alongside. "
                       "It is paid: the page lists a net allowance of 94 CHF per calendar day and health insurance, with "
                       "travel support depending on circumstances. The ideal start date is 14 June 2027.",
        "eligibility": "Bachelor's or master's students (not PhD) who have finished at least 6 semesters of full-time "
                       "study in physics, engineering, computer science or mathematics, stay enrolled for the whole "
                       "stay, and have good English. The 2027 call covers Member and Non-Member States; Bangladesh is a "
                       "Non-Member State, where the page speaks of possible recruitment, so places are limited.",
        "education_levels": ["university"],
        "official_url": "https://careers.cern/jobs/cern-summer-student-programme-2026-member-and-non-member-state/",
        "deadline": datetime(2027, 1, 21, 22, 59, tzinfo=UTC),  # 23:59 Geneva time
        "tags": ["python", "physics", "maths", "data-analysis", "research"],
        "checked": CHECKED_DEC,
        "source_note": "careers.cern job page SUMM-2027, checked 2026-12-24 (its address says 2026, the title says 2027): "
                       "apply before 21/01/2027 at 23:59 Geneva time; 94 CHF a day; at least 6 semesters. "
                       "home.cern lists Bangladesh under Non-Member States.",
    },
    {
        "title": "Türkiye Scholarships (Türkiye Bursları)",
        "category": C.study_abroad, "provider": "Republic of Türkiye",
        "description": "Scholarships for bachelor's, master's, PhD and short research study in Türkiye. The programme "
                       "gives financial support and also places you at a university. The official calendar shows the "
                       "general application period as 10 January to 20 February but prints no year, so check the site "
                       "in early January before you plan around it.",
        "eligibility": "Citizens of all countries except Türkiye. Minimum grades are 70% for bachelor's, 75% for "
                       "postgraduate and 90% for health sciences. Age limits: under 21 for bachelor's, under 30 for "
                       "master's, under 35 for PhD.",
        "education_levels": ["college", "university"],
        "official_url": "https://www.turkiyeburslari.gov.tr/",
        "tags": ["research", "programming", "data-science"],
        "checked": CHECKED_DEC,
        "source_note": "turkiyeburslari.gov.tr /calendar and /scholarshipsprograms, checked 2026-12-24: general application "
                       "period 'January 10 – February 20' with no year printed, so no deadline is set here; citizens of "
                       "all countries; grade and age limits as listed.",
    },
    {
        "title": "Australia Awards Scholarships for Bangladesh",
        "category": C.study_abroad, "provider": "Australian Government",
        "description": "Full scholarships for postgraduate study in Australia: tuition, return airfares, a contribution "
                       "to living expenses and medical insurance. The official site says applications will reopen in "
                       "early 2027, and that each year's round opens on 1 February and closes on 30 April. Scholars "
                       "agree to return home for at least two years afterwards.",
        "eligibility": "Citizens of Bangladesh (one of seven participating countries) applying for full-time "
                       "postgraduate study in the listed fields. Country-specific conditions apply; read them on the site.",
        "education_levels": ["university"],
        "official_url": "https://australiaawardsbangladesh.org/",
        "tags": ["research", "data-science"],
        "checked": CHECKED_DEC,
        "source_note": "australiaawardsbangladesh.org and australiaawardssouthasiamongolia.org/scholarships, checked "
                       "2026-12-24: 'will reopen in early 2027'; yearly pattern 1 February to 30 April, no 2027 date "
                       "printed, so no deadline is set here.",
    },
    {
        "title": "Bangladesh Robot Olympiad (route to the International Robot Olympiad)",
        "category": C.national_competition, "provider": "Bangladesh Open Source Network (BdOSN)",
        "description": "The national robotics competition that picks Bangladesh's team for the International Robot "
                       "Olympiad. The 2026 round is over: online registration closed on 22 August and the national round "
                       "ended on 12 September. The site says registration usually starts in July, so use the time before "
                       "that to build and program something small.",
        "eligibility": "Students of Bangladeshi schools and colleges in Classes 1 to 12.",
        "education_levels": ["school", "college"],
        "official_url": "https://bdro.org/",
        "tags": ["robotics", "iot", "electronics", "programming"],
        "checked": CHECKED_DEC,
        "source_note": "bdro.org (Bengali), checked 2026-12-24: Classes 1–12; registration usually starts in July; 2026 "
                       "registration ran until 22 August and the national round ended 12 September 2026. No 2027 dates yet.",
    },
    {
        "title": "LFX Mentorship (Linux Foundation)",
        "category": C.internship, "provider": "The Linux Foundation",
        "description": "Remote, mentored work on real open-source projects. Funded programmes pay a stipend in two parts, "
                       "after the midterm and final evaluations; the published total for Bangladesh is 1,500 US dollars. "
                       "Not every programme is funded, so check each one. Programmes open at different times: look for "
                       "those marked as accepting applications.",
        "eligibility": "18 or older by the start of the programme, allowed to work in the country you live in, and able "
                       "to give steady hours for the whole term.",
        "education_levels": ["university"],
        "official_url": "https://mentorship.linuxfoundation.org/docs",
        "tags": ["open-source", "git", "programming", "python"],
        "checked": CHECKED_DEC,
        "source_note": "mentorship.linuxfoundation.org/docs (mentees, stipends, stipend amounts), checked 2026-12-24: "
                       "Bangladesh stipend 1500 USD for programmes starting on or after 1 July 2026; 18+. Dates are set "
                       "per programme.",
    },
    {
        "title": "MLH Fellowship: Software Engineering",
        "category": C.internship, "provider": "Major League Hacking",
        "description": "A 12-week remote programme where small groups contribute to real software projects with a mentor. "
                       "The next batch listed is Spring 2027, 25 January to 16 April 2027. Applications are rolling and "
                       "close a few weeks before each batch starts. An educational stipend is paid in some programmes, "
                       "not all.",
        "eligibility": "Over 18, living in a country that is not under a United States embargo, and free for at least "
                       "20 hours a week for the full 12 weeks. Students and non-students can apply.",
        "education_levels": ["university"],
        "official_url": "https://fellowship.mlh.com/programs/software-engineering",
        "tags": ["programming", "open-source", "git", "web-development"],
        "checked": CHECKED_DEC,
        "source_note": "fellowship.mlh.com/programs/software-engineering, checked 2026-12-24: Spring 2027 batch 25 Jan – "
                       "16 Apr 2027; rolling applications, no closing date printed; stipend in 'select programs'.",
    },
    {
        "title": "Technovation Challenge 2027",
        "category": C.international_competition, "provider": "Technovation",
        "description": "A free global programme where student teams build a technology or AI solution to a problem in "
                       "their community, with a mentor. Students can register from 12 October 2026 to 11 March 2027, and "
                       "projects are due on 5 May 2027.",
        "eligibility": "Not open to anyone above the age of 18. There is a girls' track and, new in 2027, a co-ed track.",
        "education_levels": ["school", "college"],
        "official_url": "https://technovationchallenge.org/competition/",
        "deadline": datetime(2027, 3, 11, 23, 59, tzinfo=UTC),
        "tags": ["ai-basics", "programming", "entrepreneurship"],
        "checked": CHECKED_DEC, "verification_status": VerificationStatus.unverified,
        "source_note": "technovationchallenge.org/competition, checked 2026-12-24: registration until March 11, 2027 at "
                       "23:59 UTC. STILL TO CONFIRM before verifying: the rules page would not open, so the minimum age, "
                       "team size, who may enter each track and whether Bangladesh is eligible are not confirmed.",
    },
]


def seed_opportunities(db: Session) -> int:
    created = 0
    for item in OPPORTUNITIES:
        if db.scalar(select(Opportunity).where(Opportunity.official_url == item["official_url"])):
            continue
        fields = {"deadline": None, "required_documents": [], "verification_status": VerificationStatus.verified, **item}
        checked = fields.pop("checked", CHECKED)
        verified = fields["verification_status"] == VerificationStatus.verified
        db.add(Opportunity(**fields, verified_at=checked if verified else None))
        created += 1
    db.commit()
    return created
