_ROWS = """
app_name|Botanical Garden Database|Databáze botanické zahrady
login|Sign in|Přihlásit se
logout|Sign out|Odhlásit se
username|Username|Uživatelské jméno
password|Password|Heslo
confirm_password|Confirm password|Potvrdit heslo
login_title|Garden collection portal|Portál sbírek zahrady
login_intro|Sign in to manage the living collection and seed catalogue.|Přihlaste se ke správě živé sbírky a nabídky semen.
setup_title|Create the first administrator|Vytvořit prvního správce
setup_intro|This one-time setup creates the administrator account. Public registration is disabled.|Toto jednorázové nastavení vytvoří účet správce. Veřejná registrace je vypnutá.
setup_admin|Administrator account|Účet správce
create_admin|Create administrator|Vytvořit správce
garden_code|BGCI garden code|Kód zahrady BGCI
garden_code_help|Use the garden code assigned by BGCI. It is required to generate IPEN codes; you can add it later in Settings.|Použijte kód zahrady přidělený organizací BGCI. Je nutný pro generování kódů IPEN; lze jej doplnit později v Nastavení.
optional|optional|nepovinné
dashboard|Overview|Přehled
collection|Collection|Sbírka
seeds|Seed harvests|Sklizně semen
seeds_and_index|Seed harvests & Index Seminum|Sklizně semen a Index Seminum
harvests_in_year|Seed harvests in|Sklizně semen v
index|Index Seminum|Index Seminum
users|Accounts|Účty
settings|Settings|Nastavení
plants|accessions|položek
harvests|seed harvests|sklizní semen
current_year|Current year|Aktuální rok
welcome|Welcome|Vítejte
you|you|vy
quick_start|Quick start|Rychlý začátek
quick_start_text|Add collection accessions, record seed harvests by year, then select this year's seed lots that are sufficient for exchange to create an Index Seminum edition.|Přidejte položky do sbírky, zaznamenejte sklizně semen podle roku a vyberte letošní šarže dostatečné pro výměnu pro vytvoření vydání Index Seminum.
open_collection|Open collection|Otevřít sbírku
record_harvest|Record seed harvest|Zaznamenat sklizeň semen
prepare_index|Prepare Index Seminum|Připravit Index Seminum
search|Search|Hledat
family|Family|Čeleď
scientific_name|Scientific name|Vědecký název
ipen|IPEN code|Kód IPEN
ipen_pending|IPEN pending|IPEN čeká na doplnění
ipen_status|IPEN status|Stav IPEN
all_ipen|All records|Všechny záznamy
ipen_missing_filter|Missing IPEN|Chybějící IPEN
ipen_assigned_filter|IPEN assigned|IPEN vyplněn
restriction_for_selected|Restriction for generated codes|Omezení pro generované kódy
assign_ipen|Generate IPEN for selected|Vygenerovat IPEN pro vybrané
ipen_generated|IPEN codes generated for selected accessions.|Kódy IPEN byly pro vybrané položky vygenerovány.
ipen_generate_confirm|Generate unknown-origin IPEN codes for selected records?|Vygenerovat kódy IPEN s neznámým původem pro vybrané záznamy?
ipen_select_missing|Select records without an IPEN code.|Vyberte záznamy bez kódu IPEN.
synonyms|Synonyms|Synonyma
origin|Origin|Původ
usecase|Use / purpose|Využití / účel
climate_zone|Climate zone|Klimatické pásmo
climate_tropical|Tropical|Tropické
climate_subtropical|Subtropical|Subtropické
climate_temperate|Temperate|Mírné
climate_mediterranean|Mediterranean|Středomořské
climate_alpine|Alpine|Alpinské
climate_aquatic|Aquatic|Vodní
climate_desert|Desert|Pouštní
climate_other|Other|Jiné
climate_unknown|Unknown|Neznámé
all_climates|All climate zones|Všechna pásma
national_collection|National collection|Národní sbírky
nc_unassigned|Unassigned|Nezařazené
all_national_collections|All national collections|Všechny národní sbírky
plant_count|Number of plants|Počet rostlin
location|Garden location|Umístění v zahradě
comments|Comments|Poznámky
sequence|No.|Č.
actions|Actions|Akce
add_plant|Add accession|Přidat položku
edit_plant|Edit accession|Upravit položku
save|Save|Uložit
cancel|Cancel|Zrušit
delete|Delete|Smazat
delete_selected|Delete selected|Smazat vybrané
select_all|Select all|Vybrat vše
filter|Filter|Filtrovat
clear|Clear|Vymazat
all_families|All families|Všechny čeledi
yes|Yes|Ano
no|No|Ne
page|Page|Strana
of|of|z
showing|Showing|Zobrazeno
records|records|záznamů
export_csv|Export CSV|Export CSV
sort_ascending|Sort ascending|Řadit vzestupně
sort_descending|Sort descending|Řadit sestupně
generated_review|Review the IPEN codes generated for the selected accessions.|Zkontrolujte vygenerované kódy IPEN pro vybrané položky.
back_collection|Back to full collection|Zpět na celou sbírku
sort_by|Sort by|Řadit podle
ipen_help|Paste an IPEN code provided with the material. Leave blank to generate an unknown-origin code (XX) using the garden's BGCI code.|Vložte kód IPEN dodaný s materiálem. Ponechte prázdné pro vygenerování kódu s neznámým původem (XX) a kódem zahrady BGCI.
ipen_restriction|Transfer restriction for generated code|Omezení předávání pro generovaný kód
no_restriction|No restriction (0)|Bez omezení (0)
restricted|Restricted (1)|S omezením (1)
family_required|Family is required.|Vyplňte čeleď.
name_required|Scientific name is required.|Vyplňte vědecký název.
invalid_ipen|Enter a valid IPEN code (country-0/1-garden-code-accession), or leave it blank for automatic generation.|Zadejte platný kód IPEN (země-0/1-kód-zahrady-přístup), nebo ponechte pole prázdné pro automatické vygenerování.
garden_code_missing|Set the garden's BGCI code in Settings before generating an IPEN code, or enter a code supplied with the material.|Před generováním kódu IPEN nastavte v Nastavení kód zahrady BGCI nebo zadejte kód dodaný s materiálem.
invalid_count|Number of plants must be a non-negative whole number.|Počet rostlin musí být nezáporné celé číslo.
plant_saved|Accession saved.|Položka byla uložena.
plant_deleted|Accession deleted.|Položka byla smazána.
plants_deleted|Selected accessions deleted.|Vybrané položky byly smazány.
no_selection|Select at least one record first.|Nejprve vyberte alespoň jeden záznam.
confirm_delete|Delete this record?|Smazat tento záznam?
confirm_bulk_delete|Delete the selected accessions?|Smazat vybrané položky?
no_records|No collection records match these filters.|Filtrům neodpovídají žádné záznamy sbírky.
new_harvest|Record a seed harvest|Zaznamenat sklizeň semen
edit_harvest|Edit seed harvest|Upravit sklizeň semen
plant|Accession|Položka
plant_search|Type a plant name to search…|Začněte psát název rostliny…
plant_search_help|Type part of the family or scientific name, then choose a matching item from the suggestions.|Zadejte část čeledi nebo vědeckého názvu a vyberte odpovídající položku z nabídky.
year|Harvest year|Rok sklizně
exchange_status|Exchange status|Stav pro výměnu
sufficient_for_exchange|Sufficient for exchange|Dostatečná pro výměnu
insufficient_for_exchange|Insufficient for exchange|Nedostatečná pro výměnu
harvest_notes|Harvest notes|Poznámky ke sklizni
harvest_saved|Seed harvest saved.|Sklizeň semen byla uložena.
harvest_deleted|Seed harvest deleted.|Sklizeň semen byla smazána.
no_harvests|No seed harvests recorded for this year.|Pro tento rok nejsou zaznamenány žádné sklizně semen.
year_required|Enter a valid harvest year.|Zadejte platný rok sklizně.
plant_required|Select an accession.|Vyberte položku.
index_intro|Select available seed lots harvested in the chosen year and save a dated catalogue snapshot.|Vyberte dostupné šarže semen sklizené ve zvoleném roce a uložte archivní vydání katalogu.
select_year|Select year|Vybrat rok
create_edition|Create edition from selected seeds|Vytvořit vydání z vybraných semen
edition_created|Index Seminum edition saved to the historical archive.|Vydání Index Seminum bylo uloženo do historického archivu.
edition_history|Historical editions|Historická vydání
archive|Archive|Archiv
edition|Edition|Vydání
generated|Created|Vytvořeno
items|Items|Položky
download_docx|Download editable DOCX|Stáhnout upravitelný DOCX
download_pdf|Download PDF|Stáhnout PDF
edition_detail|Edition contents|Obsah vydání
no_editions|No Index Seminum editions have been archived yet.|Zatím nejsou archivována žádná vydání Index Seminum.
select_seeds|Select seed lots|Vybrat šarže semen
seeds_in_year|Available seed lots in|Dostatečné šarže semen v roce
load_prev_years|Load previous 2 years|Načíst předchozí 2 roky
prefill_hint|Seed lots whose species also produced seeds in the previous two years are pre-selected; review the selection before generating.|Šarže semen, jejichž druhy plodily i v předchozích dvou letech, jsou předvybrány; před vygenerováním zkontrolujte výběr.
no_seed_selection|Choose at least one available seed lot from the selected year.|Vyberte alespoň jednu dostatečnou šarži semen ze zvoleného roku.
settings_title|Garden and Index Seminum settings|Nastavení zahrady a Index Seminum
settings_intro|These details are used on the generated DOCX and PDF. The BGCI garden code is used only when generating new IPEN codes.|Tyto údaje se použijí ve vygenerovaných souborech DOCX a PDF. Kód zahrady BGCI se používá pouze při generování nových kódů IPEN.
profile_saved|Settings saved.|Nastavení bylo uloženo.
garden_name|University|Univerzita
faculty|Faculty|Fakulta
garden_title|Garden name|Název zahrady
postal_address|Postal address|Poštovní adresa
phone|Telephone|Telefon
contact_email|Garden email|E-mail zahrady
index_email|Index Seminum contact email|Kontaktní e-mail Index Seminum
dean|Dean|Děkan
director|Garden director|Ředitel zahrady
curators|Curators (separate names with semicolons)|Kurátoři (jména oddělte středníkem)
index_coordinator|Index Seminum coordinator|Koordinátor Index Seminum
return_deadline|Order return deadline (e.g. 31 May)|Termín pro zaslání objednávky (např. 31 May)
title_image|Title-page illustration|Ilustrace titulní strany
choose_title_image|Choose a saved image|Vybrat uložený obrázek
no_title_image|No illustration|Bez ilustrace
upload_title_image|Add a new image|Přidat nový obrázek
title_image_help|Upload a PNG or JPEG; it will be added to the garden image gallery and placed beneath the Index Seminum title.|Nahrajte PNG nebo JPEG; obrázek se uloží do galerie a vloží pod název Index Seminum.
title_image_added|Image added and selected for this edition.|Obrázek byl přidán a vybrán pro toto vydání.
invalid_image|Choose a valid PNG or JPEG image no larger than 10 MB.|Vyberte platný obrázek PNG nebo JPEG do velikosti 10 MB.
accounts_title|Database accounts|Účty databáze
accounts_intro|Only administrators can create accounts or change account access.|Pouze správci mohou vytvářet účty a měnit jejich přístup.
new_account|Create account|Vytvořit účet
display_name|Display name|Zobrazované jméno
role|Role|Role
admin_role|Administrator|Správce
staff_role|Editor|Editor
create_account|Create account|Vytvořit účet
reset_password|Set new password|Nastavit nové heslo
active|Active|Aktivní
status|Status|Stav
disable|Disable|Deaktivovat
enable|Enable|Aktivovat
created|Created|Vytvořeno
account_created|Account created.|Účet byl vytvořen.
account_updated|Account updated.|Účet byl upraven.
account_error|Username must be at least 3 characters; password must be at least 12 characters.|Uživatelské jméno musí mít alespoň 3 znaky a heslo alespoň 12 znaků.
account_exists|That username is already in use.|Toto uživatelské jméno se již používá.
password_mismatch|Passwords do not match.|Hesla se neshodují.
last_admin|The last administrator account cannot be disabled or removed.|Poslední účet správce nelze deaktivovat ani odebrat.
login_failed|Username or password is incorrect, or the account is disabled.|Uživatelské jméno nebo heslo je nesprávné, případně je účet deaktivován.
password_short|Use a password with at least 12 characters.|Heslo musí mít alespoň 12 znaků.
generic_error|Something went wrong. Please try again.|Došlo k chybě. Zkuste to prosím znovu.
language|Language|Jazyk
english|English|English
czech|Čeština|Čeština
page_not_found|Page not found.|Stránka nebyla nalezena.
back|Back|Zpět
"""

MESSAGES = {"en": {}, "cs": {}}
for _row in _ROWS.strip().splitlines():
    _key, _english, _czech = _row.split("|", 2)
    MESSAGES["en"][_key] = _english
    MESSAGES["cs"][_key] = _czech


def translate(language: str, key: str) -> str:
    return MESSAGES.get(language, MESSAGES["cs"]).get(key, MESSAGES["en"].get(key, key))
