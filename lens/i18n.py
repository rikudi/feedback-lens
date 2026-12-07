"""User interface texts in English and Finnish.

The English text is the key, so templates stay readable and a missing
translation falls back to English instead of breaking the page.
"""

import re

LANGS = ("en", "fi")

FI = {
    # Navigation, header and footer
    "Teacher workspace": "Opettajan työpöytä",
    "How it works": "Näin se toimii",
    "Finished analysis": "Valmis analyysi",
    "Main": "Päävalikko",
    "Language": "Kieli",
    "Live · Claude API": "Live · Claude API",
    "Analyses run with {model}": "Analyysit ajetaan mallilla {model}",
    "Demo mode": "Demotila",
    "No API key found: only the bundled sample can be analysed":
        "API-avainta ei löytynyt: vain mukana tuleva esimerkki voidaan analysoida",
    "Student prototype for the Metropolia Student coders for AI projects application.":
        "Opiskelijan prototyyppi Metropolian Student coders for AI projects -hakemukseen.",
    "Not an official Metropolia service. Courses and feedback shown are fictional.":
        "Ei Metropolian virallinen palvelu. Kurssit ja palautteet ovat kuvitteellisia.",

    # Start page: hero
    "Teacher workspace · concept": "Opettajan työpöytä · konsepti",
    "What are your students actually saying?": "Mitä opiskelijasi oikeasti sanovat?",
    "Feedback Lens is designed as a panel on the teacher's workspace: open-ended course feedback goes in, "
    "and themes, next steps and early warning signals come out, with personal data removed and every quote checked.":
        "Feedback Lens on suunniteltu paneeliksi opettajan työpöydälle: sisään menee kurssin avoin palaute, "
        "ulos tulevat teemat, toimenpiteet ja varhaiset varoitusmerkit. Henkilötiedot poistetaan ja jokainen lainaus tarkistetaan.",
    "Try with the sample feedback": "Kokeile esimerkkipalautteella",
    "See a finished analysis": "Katso valmis analyysi",

    # Start page: how it works
    "From raw answers to a checked dashboard in four steps.":
        "Raakavastauksista tarkistettuun koontinäkymään neljässä vaiheessa.",
    "Step {n} of 4": "Vaihe {n}/4",
    "Paste the feedback": "Liitä palaute",
    "Text, a .txt file or a .csv export from the survey tool.":
        "Tekstinä, .txt-tiedostona tai kyselytyökalun .csv-vientinä.",
    "Personal data is removed": "Henkilötiedot poistetaan",
    "Names, e-mails and student numbers become placeholders on this server.":
        "Nimet, sähköpostit ja opiskelijanumerot korvataan paikkamerkeillä tällä palvelimella.",
    "Claude finds the themes": "Claude löytää teemat",
    "Answers are grouped into themes, next steps and rare but important signals.":
        "Vastaukset ryhmitellään teemoiksi, toimenpiteiksi ja harvinaisiksi mutta tärkeiksi signaaleiksi.",
    "The app checks the answer": "Sovellus tarkistaa vastauksen",
    "Every quote is matched word for word before you see it.":
        "Jokainen lainaus verrataan sanatarkasti palautteeseen ennen kuin näet sen.",
    "36 open-ended answers": "36 avointa vastausta",
    "Weeks 3–5 went way too fast.": "Viikot 3–5 menivät aivan liian nopeasti.",
    "answered questions in Teams really fast.": "vastasi kysymyksiin Teamsissa todella nopeasti.",
    "My student number is": "Opiskelijanumeroni on",
    "and my grade is still missing.": "ja arvosanani puuttuu yhä.",
    "[NAME]": "[NIMI]",
    "[NUMBER]": "[NUMERO]",
    "2 items removed. Nothing has left this server yet.":
        "2 tietoa poistettu. Mitään ei ole vielä lähtenyt tältä palvelimelta.",
    "Themes found by Claude": "Clauden löytämät teemat",
    "Hands-on learning": "Käytännön harjoitukset",
    "Pace of the async JavaScript weeks": "Asynkronisen JavaScriptin viikkojen tahti",
    "Late project rubric": "Myöhässä tullut arviointikriteeristö",
    "Raised by one student: the recordings have no captions.":
        "Yhden opiskelijan nosto: tallenteissa ei ole tekstitystä.",
    # A real Finnish answer from the sample, so the "verified" example is not a translation.
    "The rubric came out two weeks before the deadline.":
        "Kurssi oli liian helppo alussa ja liian vaikea lopussa.",
    "An invented quote would be flagged here, not shown as a student's words.":
        "Keksitty lainaus merkittäisiin tässä, eikä sitä näytettäisi opiskelijan sanoina.",
    "quotes verified": "lainausta tarkistettu",
    "personal data items removed": "henkilötietoa poistettu",
    "Open the finished analysis": "Avaa valmis analyysi",

    # Start page: workspace panels
    "My course implementations": "Omat toteutukseni",
    "Fictional courses that show how the panel would list feedback waiting for you.":
        "Kuvitteellisia kursseja, jotka näyttävät, miten paneeli listaisi sinua odottavat palautteet.",
    "Web Development Fundamentals": "Web-kehityksen perusteet",
    "Autumn 2026 · sample data": "Syksy 2026 · esimerkkiaineisto",
    "Open-ended answers": "Avoimia vastauksia",
    "Introduction to Databases": "Tietokantojen perusteet",
    "Autumn 2026 · survey open until 18 Dec": "Syksy 2026 · kysely auki 18.12. asti",
    "Software Project 1": "Ohjelmistoprojekti 1",
    "Autumn 2026 · survey open until 20 Dec": "Syksy 2026 · kysely auki 20.12. asti",
    "Load the sample feedback": "Lataa esimerkkipalaute",
    "Feedback responses": "Palautevastaukset",
    "one per line, or separated by blank lines": "yksi rivillään tai tyhjillä riveillä erotettuna",
    "The weekly labs were the best part of the course...": "Viikkoharjoitukset olivat kurssin parasta antia...",
    "…or upload a file": "…tai lataa tiedosto",
    ".txt or .csv export, up to 1 MB": ".txt- tai .csv-vienti, enintään 1 Mt",
    "Course": "Kurssi",
    "optional": "valinnainen",
    "e.g. Web Development Fundamentals, autumn 2026": "esim. Web-kehityksen perusteet, syksy 2026",
    "Report language": "Raportin kieli",
    "Names to remove": "Poistettavat nimet",
    "teachers and assistants, comma separated": "opettajat ja assistentit pilkuilla erotettuna",
    "e.g. Laura Mäkinen, Jussi": "esim. Laura Mäkinen, Jussi",
    "E-mail addresses, phone numbers, student numbers, links, @-handles and the names above are replaced with placeholders":
        "Sähköpostiosoitteet, puhelinnumerot, opiskelijanumerot, linkit, @-tunnukset ja yllä annetut nimet korvataan paikkamerkeillä",
    "before": "ennen kuin",
    "anything is sent to the model.": "mitään lähetetään mallille.",
    "Analyse feedback": "Analysoi palaute",
    "Latest analysis": "Viimeisin analyysi",
    "{responses} responses · {themes} themes · {ok}/{total} quotes verified":
        "{responses} vastausta · {themes} teemaa · {ok}/{total} lainausta tarkistettu",
    "Open the dashboard": "Avaa koontinäkymä",
    "No saved analysis yet.": "Tallennettua analyysia ei vielä ole.",
    "Good to know": "Hyvä tietää",
    "Rare but important comments, such as accessibility or wellbeing, are shown separately so they are not lost.":
        "Harvinaiset mutta tärkeät kommentit, kuten saavutettavuus tai jaksaminen, näytetään erikseen, jotta ne eivät huku.",
    "The report can be downloaded as Markdown for the course report.":
        "Raportin voi ladata Markdown-tiedostona kurssiraporttia varten.",
    "You can see exactly what was sent to the model.": "Näet tarkalleen, mitä mallille lähetettiin.",

    # Course catalogue
    "Autumn 2026": "Syksy 2026",
    "Spring 2026": "Kevät 2026",
    "implementations where you are the teacher": "toteutukset, joissa olet opettajana",
    "Search courses": "Hae kursseja",
    "Mock catalogue: all courses are fictional.": "Mallikatalogi: kaikki kurssit ovat kuvitteellisia.",
    "Where does this list come from?": "Mistä tämä lista tulee?",
    "Search by course name or code": "Hae kurssin nimellä tai tunnuksella",
    "Show": "Näytä",
    "All": "Kaikki",
    "Ready to analyse": "Valmis analysoitavaksi",
    "Survey open": "Kysely auki",
    "Analysed": "Analysoitu",
    "Too few answers": "Liian vähän vastauksia",
    "{n} answers so far · closes {day}": "{n} vastausta tähän mennessä · sulkeutuu {day}",
    "{n} answers · analysed {day}": "{n} vastausta · analysoitu {day}",
    "{n} answers · closed {day}": "{n} vastausta · sulkeutui {day}",
    "No courses match the search.": "Haulla ei löytynyt kursseja.",
    "About this list": "Tietoa tästä listasta",
    "Where does the course data come from?": "Mistä kurssitiedot tulevat?",
    "In this demo, from a mock file (data/courses.json): every course and number is fictional. In real use the list would come from the school's study register and the answers from the course feedback survey, so the teacher would not need to copy anything by hand.":
        "Tässä demossa mallitiedostosta (data/courses.json): kaikki kurssit ja luvut ovat kuvitteellisia. Oikeassa käytössä lista tulisi oppilaitoksen opintorekisteristä ja vastaukset kurssipalautekyselystä, eikä opettajan tarvitsisi kopioida mitään käsin.",
    "Which courses are shown?": "Mitkä kurssit näytetään?",
    "All your own implementations from the current and the previous term. Nothing is hidden: the status shows whether the survey is still open, ready to analyse, already analysed or has too few answers. Analysed courses stay in the list so you can reopen their dashboard, and the filter above narrows the list.":
        "Kaikki omat toteutuksesi kuluvalta ja edelliseltä lukukaudelta. Mitään ei piiloteta: tila kertoo, onko kysely vielä auki, valmis analysoitavaksi, jo analysoitu vai onko vastauksia liian vähän. Analysoidut kurssit pysyvät listassa, jotta voit avata niiden koontinäkymän uudelleen, ja yllä olevalla suodattimella voit rajata listaa.",
    "Selected course": "Valittu kurssi",
    "Students": "Opiskelijoita",
    "Answers": "Vastauksia",
    "Response rate": "Vastausprosentti",
    "Analysed on {day} – {themes} themes, {ok}/{total} quotes verified. The {n} answers are loaded below, so you can also run the analysis again.":
        "Analysoitu {day} – {themes} teemaa, {ok}/{total} lainausta tarkistettu. Kurssin {n} vastausta on ladattu alle, joten voit myös ajaa analyysin uudelleen.",
    "The {n} answers of this course are loaded below. This is the sample course of the demo.":
        "Tämän kurssin {n} vastausta on ladattu alle. Tämä on demon esimerkkikurssi.",
    "This is a mock course: its feedback is not included in the demo. Paste your own feedback below, or pick the sample course to see the whole flow.":
        "Tämä on mallikurssi: sen palautteet eivät ole mukana demossa. Liitä oma palautteesi alle tai valitse esimerkkikurssi, niin näet koko kulun.",
    "Pick the sample course": "Valitse esimerkkikurssi",
    "Feedback": "Palaute",
    "How do you want to add the feedback?": "Miten haluat lisätä palautteen?",
    "Paste text": "Liitä teksti",
    "Upload a file": "Lataa tiedosto",
    "Paste the answers here.": "Liitä vastaukset tähän.",
    "Choose a file": "Valitse tiedosto",
    "about {n} answers": "noin {n} vastausta",
    "{n} answers": "{n} vastausta",
    "The file is ready. Start the analysis from this file?": "Tiedosto on valmis. Aloitetaanko analyysi tästä tiedostosta?",
    "The report settings in step 2 are used as they are now.": "Kohdan 2 raporttiasetuksia käytetään sellaisina kuin ne nyt ovat.",
    "Analyse this file": "Analysoi tämä tiedosto",
    "Remove the file and paste text instead": "Poista tiedosto ja liitä teksti",
    "Shown as the title of the report": "Näkyy raportin otsikkona",
    "Leave empty if there are no names to remove": "Jätä tyhjäksi, jos poistettavia nimiä ei ole",
    "Report settings": "Raportin asetukset",
    "Course name in the report": "Kurssin nimi raportissa",

    # Progress view
    "Analysing feedback": "Palautetta analysoidaan",
    "Removing personal data": "Poistetaan henkilötiedot",
    "Runs on this server, nothing has left yet": "Tehdään tällä palvelimella, mitään ei ole vielä lähetetty",
    "Finding themes with Claude": "Etsitään teemat Clauden avulla",
    "Usually under a minute; a saved analysis opens at once": "Yleensä alle minuutti; tallennettu analyysi avautuu heti",
    "{n} items removed from {m} answers": "{n} tietoa poistettu {m} vastauksesta",
    "The connection to the server was lost. Try again.": "Yhteys palvelimeen katkesi. Yritä uudelleen.",
    "Verifying quotes and counts": "Tarkistetaan lainaukset ja luvut",
    "Every quote is matched against the feedback": "Jokainen lainaus verrataan palautteeseen",
    "s elapsed. The steps are reported by the server; only the bar is an estimate.":
        "s kulunut. Vaiheet tulevat palvelimelta; vain palkki on arvio.",

    # Result page
    "Feedback summary": "Palautteen yhteenveto",
    "Analysed {date} with {model}": "Analysoitu {date} mallilla {model}",
    "saved analysis": "tallennettu analyysi",
    "Course feedback": "Kurssipalaute",
    "Key figures": "Avainluvut",
    "responses analysed": "vastausta analysoitu",
    "themes found": "teemaa löydetty",
    "quotes verified word for word": "lainausta tarkistettu sanatarkasti",
    "Summary": "Yhteenveto",
    "Sentiment of responses": "Vastausten sävy",
    "Sentiment: {positive} positive, {mixed} mixed, {neutral} neutral, {negative} negative":
        "Sävy: {positive} myönteistä, {mixed} ristiriitaista, {neutral} neutraalia, {negative} kielteistä",
    "responses": "vastausta",
    "positive": "myönteinen",
    "mixed": "ristiriitainen",
    "neutral": "neutraali",
    "negative": "kielteinen",
    "Responses per theme": "Vastaukset teemoittain",
    "{n} of {total} responses": "{n} / {total} vastauksesta",
    "A response can belong to more than one theme.": "Sama vastaus voi kuulua useaan teemaan.",
    "Next steps for the next implementation": "Toimenpiteet seuraavalle toteutukselle",
    "small effort": "pieni työmäärä",
    "medium effort": "kohtalainen työmäärä",
    "large effort": "suuri työmäärä",
    "Raised by few, still important": "Harvan mainitsemia, silti tärkeitä",
    "response": "vastaus",
    "Themes": "Teemat",
    "verified": "tarkistettu",
    "Found word for word in the feedback": "Löytyy sanatarkasti palautteesta",
    "not found in feedback": "ei löydy palautteesta",
    "This quote does not appear in the feedback": "Tätä lainausta ei ole palautteessa",
    "Keep doing": "Säilytä nämä",
    "Caveats": "Varaukset",
    "Can you trust this?": "Voiko tähän luottaa?",
    "Quotes found word for word": "Lainaukset löytyvät sanatarkasti",
    "Responses covered by a theme": "Vastauksista kuuluu johonkin teemaan",
    "Responses with a sentiment": "Vastauksilla on sävyluokka",
    "Invalid response ids": "Virheellisiä vastausviittauksia",
    "Personal data removed": "Henkilötietoja poistettu",
    "Removed before analysis:": "Poistettu ennen analyysia:",
    "email": "sähköposti",
    "link": "linkki",
    "handle": "käyttäjätunnus",
    "phone": "puhelinnumero",
    "number": "numerotunniste",
    "name": "nimi",
    "nothing": "ei mitään",
    "Sentiment numbers are counted by the app from per-response labels, not taken from the model's summary.":
        "Sävyluvut sovellus laskee itse vastauskohtaisista luokista, eikä niitä oteta mallin yhteenvedosta.",
    "Show exactly what was sent to the model": "Näytä tarkalleen, mitä mallille lähetettiin",
    "Analyse other feedback": "Analysoi toinen palaute",
    "Download as Markdown": "Lataa Markdown-tiedostona",

    "You are here": "Olet tässä",
    "Download the report": "Lataa raportti",
    "themes from {n} responses": "teemaa {n} vastauksesta",
    "Sections of the analysis": "Analyysin osiot",
    "Overview": "Yleiskuva",
    "Full report and checks": "Koko raportti ja tarkistukset",
    "In one sentence": "Yhdellä lauseella",
    "Working well": "Toimii hyvin",
    "Main problems": "Suurimmat ongelmat",
    "Do first": "Tee ensin",
    "All next steps": "Kaikki toimenpiteet",
    "These points are the short version.": "Nämä kohdat ovat lyhyt versio.",
    "Read the full written summary": "Lue koko kirjoitettu yhteenveto",
    "Open the themes": "Avaa teemat",
    "Written summary": "Kirjoitettu yhteenveto",
    "The downloaded report contains this summary, the next steps, all themes with quotes and the checks.":
        "Ladattava raportti sisältää tämän yhteenvedon, toimenpiteet, kaikki teemat lainauksineen ja tarkistukset.",
    "Back to the workspace": "Takaisin työpöydälle",
    "Test file for this course: {file} ({n} fictional answers). Download it and upload it in step 1 to try an analysis from a survey export.":
        "Testitiedosto tälle kurssille: {file} ({n} kuvitteellista vastausta). Lataa se ja lähetä kohdassa 1, niin voit kokeilla analyysia kyselyn viennistä.",
    "Download the test file": "Lataa testitiedosto",

    # About page
    "About the demo": "Tietoa demosta",
    "How this was built": "Miten tämä rakennettiin",
    "Feedback Lens is a small web app that reads open-ended course feedback for the teacher. This page explains in plain language why it exists, how it works and what it is made of.":
        "Feedback Lens on pieni verkkosovellus, joka lukee kurssin avoimen palautteen opettajan puolesta. Tämä sivu kertoo tavallisella kielellä, miksi se on tehty, miten se toimii ja mistä se on rakennettu.",
    "The problem": "Ongelma",
    "Open-ended answers are the most useful part of a course feedback survey, and the part that gets skimmed. Reading and grouping hundreds of answers properly takes hours.":
        "Avoimet vastaukset ovat kurssipalautteen hyödyllisin osa, ja juuri se osa, joka luetaan vain silmäillen. Satojen vastausten huolellinen lukeminen ja ryhmittely vie tunteja.",
    "The goal": "Tavoite",
    "Turn the answers into themes, next steps and warning signals in about a minute, so the teacher's time goes to improving the course, not to sorting text.":
        "Muuttaa vastaukset teemoiksi, toimenpiteiksi ja varoitusmerkeiksi noin minuutissa, jotta opettajan aika menee kurssin kehittämiseen eikä tekstin lajitteluun.",
    "The promise": "Lupaus",
    "No personal data is sent to the AI service, and no quote is shown as a student's words unless it is found word for word in the feedback.":
        "Henkilötietoja ei lähetetä tekoälypalveluun, eikä mitään lainausta näytetä opiskelijan sanoina, ellei se löydy palautteesta sanatarkasti.",
    "What happens to the feedback": "Mitä palautteelle tapahtuu",
    "Read": "Lue",
    "Protect": "Suojaa",
    "Analyse": "Analysoi",
    "Verify": "Tarkista",
    "Show": "Näytä",
    "Pasted text or a .txt / .csv file is split into separate answers.":
        "Liitetty teksti tai .txt-/.csv-tiedosto jaetaan erillisiksi vastauksiksi.",
    "Names, e-mails, phone and student numbers and links are replaced with placeholders on this server.":
        "Nimet, sähköpostit, puhelin- ja opiskelijanumerot sekä linkit korvataan paikkamerkeillä tällä palvelimella.",
    "Claude groups the cleaned answers into themes and must reply in a fixed data structure.":
        "Claude ryhmittelee siivotut vastaukset teemoiksi, ja sen on vastattava ennalta määrätyssä tietorakenteessa.",
    "The app checks every quote against the feedback and counts the numbers itself.":
        "Sovellus tarkistaa jokaisen lainauksen palautetta vasten ja laskee luvut itse.",
    "Key points first, details on tabs, and the whole report as a download.":
        "Ensin pääkohdat, yksityiskohdat välilehdillä ja koko raportti ladattavana.",
    "Technologies": "Teknologiat",
    "The web server: receives the feedback, runs the steps above and builds the pages.":
        "Verkkopalvelin: ottaa palautteen vastaan, ajaa yllä olevat vaiheet ja rakentaa sivut.",
    "Page templates. The HTML is built on the server, so there is no front-end framework to install or build.":
        "Sivupohjat. HTML rakennetaan palvelimella, joten erillistä käyttöliittymäkehystä ei tarvitse asentaa tai kääntää.",
    "The language model that reads and groups the answers. Structured outputs force its reply into a fixed JSON form.":
        "Kielimalli, joka lukee ja ryhmittelee vastaukset. Rakenteinen vastausmuoto pakottaa sen vastauksen kiinteään JSON-muotoon.",
    "Hand-written styles and a few small scripts. No UI framework and no chart library: the charts are SVG and CSS drawn by the server.":
        "Käsin kirjoitetut tyylit ja muutama pieni skripti. Ei käyttöliittymäkehystä eikä kaaviokirjastoa: kaaviot ovat palvelimen piirtämää SVG:tä ja CSS:ää.",
    "The only UI library used: open-source icons (ISC licence), bundled with the app.":
        "Ainoa käytetty käyttöliittymäkirjasto: avoimen lähdekoodin kuvakkeet (ISC-lisenssi), jotka kulkevat sovelluksen mukana.",
    "Open fonts, bundled locally so that no visitor data goes to a font service.":
        "Avoimet fontit, jotka ovat sovelluksen mukana, jotta kävijän tietoja ei mene fonttipalveluun.",
    "Automatic tests for data removal, file reading, verification, the catalogue and the translations.":
        "Automaattiset testit henkilötietojen poistolle, tiedostojen luvulle, tarkistukselle, katalogille ja käännöksille.",
    "Two interface languages from one plain dictionary, without a translation library.":
        "Kaksi käyttöliittymäkieltä yhdestä sanakirjasta, ilman käännöskirjastoa.",
    "Design: Metropolia's public brand guidelines": "Ulkoasu: Metropolian julkinen brändiohjeisto",
    "Brand colours used": "Käytetyt brändivärit",
    "Colours and the style of the charts follow Metropolia's public visual guidelines.":
        "Värit ja kaavioiden tyyli noudattavat Metropolian julkista visuaalista ohjeistoa.",
    "Open the guidelines": "Avaa ohjeisto",
    "Metropolia's own typeface is licensed, so the app uses the free alternatives: Space Grotesk for headings and Inter for text.":
        "Metropolian oma kirjasintyyppi on lisensoitu, joten sovellus käyttää vapaita vaihtoehtoja: Space Grotesk otsikoissa ja Inter leipätekstissä.",
    "The Metropolia logo and the M element are deliberately not used: this is a student prototype, not an official service.":
        "Metropolian logoa ja M-elementtiä ei tarkoituksella käytetä: tämä on opiskelijan prototyyppi, ei virallinen palvelu.",
    "The layout borrows the structure of the OMA portal (top navigation, panels with coloured headers), because the tool is imagined as one panel on the teacher's desktop.":
        "Asettelu lainaa OMA-portaalin rakennetta (ylänavigaatio, värillisillä otsikoilla varustetut paneelit), koska työkalu on ajateltu yhdeksi paneeliksi opettajan työpöydälle.",
    "What is real": "Mikä on aitoa",
    "Claude is used only for this demo: one file talks to the model, so another model can be plugged in without changing the rest.":
        "Claudea käytetään vain tässä demossa: malliin on yhteydessä yksi tiedosto, joten toisen mallin voi vaihtaa tilalle muuttamatta muuta sovellusta.",
    "The same input is never analysed twice, and new analyses are limited per visitor and per day to keep costs fixed.":
        "Samaa syötettä ei analysoida kahdesti, ja uusia analyyseja rajoitetaan kävijää ja päivää kohden, jotta kulut pysyvät kurissa.",
    "Removal of personal data, the analysis with Claude and the verification of quotes all run for real.":
        "Henkilötietojen poisto, analyysi Claudella ja lainausten tarkistus ajetaan kaikki oikeasti.",
    "The saved sample analyses were produced by the app with real API calls.":
        "Tallennetut esimerkkianalyysit sovellus on tuottanut oikeilla API-kutsuilla.",
    "With an API key you can analyse your own text or file.":
        "API-avaimella voit analysoida oman tekstisi tai tiedostosi.",
    "What is mock": "Mikä on kuvitteellista",
    "The course catalogue, the teacher and all figures in it are fictional.":
        "Kurssikatalogi, opettaja ja kaikki sen luvut ovat kuvitteellisia.",
    "The feedback texts are synthetic, written for the demo.":
        "Palautetekstit ovat synteettisiä, demoa varten kirjoitettuja.",
    "Nothing is connected to Metropolia's systems.": "Mikään ei ole yhteydessä Metropolian järjestelmiin.",
    "Who made it and how": "Kuka teki ja miten",
    "Made by Riku Kaartoaho in December 2026 as the coding assignment for Metropolia's Student coders for AI projects position. It was built with Claude Code, an AI coding agent: the author chose the problem and what the tool must guarantee, the agent wrote most of the code, and the author reviewed and tested the result.":
        "Tekijä on Riku Kaartoaho, joulukuu 2026. Sovellus on koodaustehtävä Metropolian Student coders for AI projects -paikkaa varten. Se rakennettiin Claude Codella, tekoälyä käyttävällä koodausagentilla: tekijä valitsi ongelman ja sen, mitä työkalun pitää taata, agentti kirjoitti suurimman osan koodista, ja tekijä tarkisti ja testasi tuloksen.",
    "Source code on GitHub": "Lähdekoodi GitHubissa",
    "Live demo": "Live-demo",
    "Try the demo": "Kokeile demoa",

    # Markdown export
    "course": "kurssi",
    "{n} responses, analysed {date} with {model}.": "{n} vastausta, analysoitu {date} mallilla {model}.",
    "Sentiment: {positive} positive, {mixed} mixed, {neutral} neutral, {negative} negative.":
        "Sävy: {positive} myönteistä, {mixed} ristiriitaista, {neutral} neutraalia, {negative} kielteistä.",
    "Next steps": "Toimenpiteet",
    "{n} responses": "{n} vastausta",
    "not found in the feedback": "ei löydy palautteesta",
    "Quotes verified against the feedback: {ok}/{total}. Personal data removed before analysis: {n} items.":
        "Lainauksia tarkistettu palautetta vasten: {ok}/{total}. Henkilötietoja poistettu ennen analyysia: {n} kpl.",

    # Errors
    "No saved demo analysis yet. Create one with: flask --app app make-demo":
        "Tallennettua demoanalyysia ei vielä ole. Luo se komennolla: flask --app app make-demo",
    "Demo mode can only show the bundled sample analysis. Add ANTHROPIC_API_KEY to .env to analyse your own feedback.":
        "Demotilassa voi katsoa vain mukana tulevan esimerkkianalyysin. Lisää ANTHROPIC_API_KEY .env-tiedostoon, niin voit analysoida omaa palautetta.",
    "The demo has used up today's new analyses. The saved sample analyses still work.":
        "Demon tämän päivän uudet analyysit on käytetty. Tallennetut esimerkkianalyysit toimivat edelleen.",
    "The CSV file needs a header row and at least one answer.":
        "CSV-tiedostossa pitää olla otsikkorivi ja vähintään yksi vastaus.",
    "Could not read the file. Save it as UTF-8 and try again.":
        "Tiedostoa ei voitu lukea. Tallenna se UTF-8-muodossa ja yritä uudelleen.",
    "The API key was rejected. Check ANTHROPIC_API_KEY in .env.":
        "API-avain hylättiin. Tarkista ANTHROPIC_API_KEY .env-tiedostosta.",
    "The API is rate limiting requests. Wait a minute and try again.":
        "API rajoittaa pyyntöjä. Odota hetki ja yritä uudelleen.",
    "Could not reach the API. Check the internet connection.":
        "API:in ei saatu yhteyttä. Tarkista verkkoyhteys.",
    "The model declined to analyse this feedback.": "Malli kieltäytyi analysoimasta tätä palautetta.",
    "The answer was cut short. Try a smaller batch of feedback.":
        "Vastaus katkesi kesken. Kokeile pienemmällä palaute-erällä.",
    "The model returned no analysis.": "Malli ei palauttanut analyysia.",
}

# Error messages that carry a number: English pattern -> Finnish template.
FI_PATTERNS = [
    (re.compile(r"You have reached the limit of (\d+) new analyses per hour\. Try again later\."),
     "Olet käyttänyt tunnin {0} uutta analyysia. Yritä myöhemmin uudelleen."),
    (re.compile(r"Add at least (\d+) feedback responses\."), "Lisää vähintään {0} palautevastausta."),
    (re.compile(r"This demo handles at most (\d+) responses at a time\."),
     "Tämä demo käsittelee enintään {0} vastausta kerrallaan."),
    (re.compile(r"The feedback is longer than ([\d,]+) characters\. Split it into smaller batches\."),
     "Palaute on pidempi kuin {0} merkkiä. Jaa se pienempiin eriin."),
    (re.compile(r"The API returned an error \((\d+)\)\. Try again later\."),
     "API palautti virheen ({0}). Yritä myöhemmin uudelleen."),
]


def translate(lang: str, text: str, **values) -> str:
    """The text in the given language, with {placeholders} filled in."""
    if lang == "fi":
        if text in FI:
            text = FI[text]
        else:
            for pattern, template in FI_PATTERNS:
                match = pattern.fullmatch(text)
                if match:
                    return template.format(*(g.replace(",", " ") for g in match.groups()))
    return text.format(**values) if values else text
