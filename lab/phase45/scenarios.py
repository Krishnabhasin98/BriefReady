"""Synthetic authoring without model predictions. Final five projects and final four items per bank reserved for evaluation."""
import random
from lab.benchmark import cases,normalize
from backend.train_models import records
SEED=4516
BANK={
"Website":(
"bakery storefront|dental website|bookshop portal|school website|gallery site|cycling store|hostel portal|repair website|tutoring site|nursery storefront|festival website|coaching portal|coffee store|volunteer website|shelter site|studio portfolio|clinic portal|charity website|theatre site|artisan storefront|observatory website|vineyard storefront|orchestra portal|aquarium site|campsite website",
"contact form|search|WordPress|5 pages|booking form|photo gallery|newsletter signup|French translation|interactive map|FAQ section|mobile navigation|event calendar|staff directory|visitor counter|language selector|a sitemap",
"login|blog|payments|chat|customer accounts|animation|ads|popups|tracking pixels|autoplay|forums|social embeds",
"live support|a video header|a callback button|a member area|online ordering|a dark theme|a carousel|an enquiry widget|a virtual tour|a testimonial slider|a share button|a price calculator"),
"Mobile app":(
"commuting app|study app|delivery app|parking app|wellness app|library app|cycling app|travel app|attendance app|fitness app|recipe app|music app|recycling app|ticketing app|community app|budgeting app|volunteer app|gardening app|language app|campus app|stargazing app|fishing app|petcare app|hiking app|museum app",
"Android|iOS|push notifications|offline mode|Google login|QR scanning|Flutter|6 screens|biometric unlock|profile editing|text resizing|in-app search|tablet support|voice input|encrypted backups|device pairing",
"payments|ads|chat|GPS tracking|leaderboards|social buttons|widgets|video calls|subscriptions|third-party analytics|cloud sync|contact uploads",
"SMS reminders|a tutorial|photo uploads|data export|dark mode|a help centre|a calendar view|a referral screen|speech playback|multilingual menus|offline search|a PIN keypad"),
"Design":(
"cafe branding|festival poster|gaming logo|charity brochure|retail packaging|travel banner|clinic branding|student handbook|product catalogue|wedding invitation|conference artwork|album cover|fashion campaign|bakery branding|concert flyer|school prospectus|fitness branding|museum signage|hotel branding|agency portfolio|aquarium branding|farmers market|science exhibit|nursery mural|podcast cover",
"Figma files|a PDF proof|two layouts|navy blue|vector artwork|a monochrome version|a square format|print margins|a transparent PNG|three concepts|a typography guide|an SVG file|CMYK artwork|an A3 proof|editable layers|a colour palette",
"gradients|stock images|shadows|photography|serif fonts|red backgrounds|3D effects|watermarks|italics|neon colours|metallic finishes|decorative borders",
"a mascot|a second palette|custom lettering|a mockup|an icon set|a vertical version|a brand pattern|a tagline|a foil effect|a QR badge|a hand-drawn motif|a textured background"),
"Content":(
"travel newsletter|course guide|product article|museum script|college blog|founder interview|sales email|brand story|software manual|event announcement|press release|charity appeal|research summary|workshop guide|launch copy|podcast script|campaign copy|training guide|recipe article|policy explainer|botany newsletter|marathon announcement|craft tutorial|energy report|tourism guide",
"500 words|a Hindi translation|a headline|three sections|a glossary|a summary|SEO keywords|four examples|a short introduction|a call to action|a title page|an outline|a bilingual edition|a reading list|a sidebar|an executive summary",
"hashtags|pricing|emojis|jargon|external links|sponsor mentions|first person narration|quotes|product endorsements|slang|footnotes|discount codes",
"a checklist|an infographic|a shorter edition|a case study|a question section|a comparison table|an author bio|a checklist for readers|a diagram|a reading exercise|an audio edition|a bibliography"),
"Other":(
"inventory dashboard|payroll report|ticketing system|delivery tracker|enrolment tool|rent calculator|survey platform|warehouse system|timesheet tool|procurement tracker|library database|sales dashboard|warranty tracker|shipping report|staff scheduler|admissions tool|expense tracker|invoice system|booking manager|donation tracker|canteen dashboard|fleet scheduler|maintenance tracker|archive database|supplier report",
"CSV export|a dashboard|email reminders|Python|a search bar|a spreadsheet|PDF output|a date filter|an audit log|daily backups|a REST API|role permissions|PostgreSQL|a status filter|a bulk editor|an approval queue",
"payments|mobile app|chat|public access|advertising|password sharing|cloud storage|SMS messages|manual imports|live maps|social features|push alerts",
"a help guide|data charts|barcode scanning|automatic summaries|a print view|a chatbot|a data dictionary|a preview mode|duplicate detection|a keyboard shortcut|a pivot table|a comment panel")
}
STYLES="tentative visual budget deadline hinglish conflicting_budget conflicting_deadline open_scope priority comparison".split()
GAPS={"budget":"What spending limit has been agreed?","definitionOfDone":"Which acceptance criteria determine sign-off?","timeline":"What is the delivery deadline?"}


def uncertain(style,x,rng,held):
    n=rng.randrange(12,85)*1000
    if held:
        return [f"we are debating {x}","something with a more refined feel",f"could we stay near ₹{n:,}",
            "around the next school break",f"{x} ka abhi pakka nahi hai",
            f"one email caps costs at ₹{n:,}, another at ₹{n+9000:,}",
            "delivery is listed as both 4 May and 18 May","anything else a first release needs",
            f"no decision yet on {x}","the same quality as the leading brands"][style]
    return rng.choice([
        [f"maybe {x}",f"possibly {x}",f"we might want {x}"],
        ["modern","clean","professional","minimal","sleek","something fresh"],
        [f"roughly ₹{n:,}",f"around USD {n//10:,}","budget is flexible","as affordable as possible"],
        ["ASAP","before the holiday rush","next month","soon","as soon as possible"],
        [f"shayad {x} bhi",f"{x} ho sake toh","jaldi","thoda premium look"],
        [f"finance says ₹{n:,} but the owner says ₹{n+5000:,}",f"budget is both USD {n//10} and USD {n//10+300} in our notes"],
        ["sales says Monday but operations insists on Friday","the brief says 5 June but the email says 19 June","two deadlines are listed, 10 July and 2 August"],
        ["the usual extras","a few more things","standard features","something simple","whatever else is needed"],
        [f"{x} if possible",f"ideally {x}",f"{x} would be nice to have"],
        ["a premium feel like Apple","something similar to our competitor","a look like our previous campaign","the same polish as a leading brand"]][style])


def render(p,c,u,mix,held,i):
    if held:
        return [f"Our team is reviewing the {p}. Still unresolved: {u}. We agreed on one instruction: {c}.",
                f"Could you quote for the {p}? {c}. A colleague also wrote “{u}”. We need to clarify that."][i]
    if mix:
        return [f"{p.capitalize()} ke liye ek request hai. {c}. Baaki: {u}.",
            f"Team bol rahi hai {u}. {p.capitalize()} ke liye: {c}.",
            f"Humein {p} chahiye. {c}. Aur {u}.",
            f"Client ka message: {u}. Final instruction for the {p}: {c}.",
            f"{p.capitalize()} banana hai. {c}. Ek aur baat, {u}."][i]
    return [f"We need a new {p}. {c}. Another note from the team: {u}.",
            f"Hi, can you help with our {p}? The client says {u}. {c}.",
            f"Project: {p}. Agreed scope: {c}. Open question: {u}.",
            f"Regarding the {p}, the client wrote “{u}”. The firm instruction is this: {c}.",
            f"Quick brief for the {p} — {c}. The rest is still up for discussion ({u})."][i]


def generate():
    seen={normalize(r["original_request"]) for r in records()} | {normalize(r["request"]) for r in cases()}
    for held in (False,True):
        rng=random.Random(SEED+held)
        serial=0
        for cat,lists in BANK.items():
            projects,needs,exclusions,extras=[x.split("|") for x in lists]
            for j,p in enumerate(projects[-5:] if held else projects[:-5]):
                for k,style in enumerate(STYLES):
                    for i in range(2 if held else 5):
                        serial+=1
                        neg=(j+k+i)%4==0
                        pool=exclusions if neg else needs
                        target=rng.choice(pool[-4:] if held else pool[:-4])
                        req=("No " if neg else "Include ")+target
                        u=uncertain(k,rng.choice(extras[-4:] if held else extras[:-4]),rng,held)
                        text=render(p,req,u,k==4,held,i)
                        c=req if neg else target
                        pos=text.index(req)+len(req)-len(c)
                        assert text[pos:pos+len(c)]==c and text.count(c)==text.count(u)==1 and normalize(text) not in seen,text
                        seen.add(normalize(text))
                        allowed=list(GAPS)
                        if "budget" in style: allowed.remove("budget")
                        if "deadline" in style or "jaldi" in u: allowed.remove("timeline")
                        gap=rng.choice(allowed)
                        prefix="E" if held else "S"
                        task=f"Verify {p} exclusions carefully" if neg else f"Review {p} requirements carefully"
                        assert len(task.split())==5
                        yield dict(brief_id=f"{prefix}{serial:04}",family_id=f"{prefix}-{cat[:3]}-{j+1:02}",
                            split="evaluation_only" if held else "development",source="synthetic",
                            category=cat,project=p,style=style,template_id=f"{prefix}-{'mix' if k==4 and not held else 'base'}-{i}",
                            language="Hinglish" if k==4 else "English",task=task,request=text,
                            confirmed=c,polarity="excluded" if neg else "required",unclear=u,
                            missing_field=gap,missing_question=GAPS[gap],review="rule_authored_unreviewed",
                            confirmed_start=pos,confirmed_end=pos+len(c),unclear_start=text.index(u),
                            unclear_end=text.index(u)+len(u))
