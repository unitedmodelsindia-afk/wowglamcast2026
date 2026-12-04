NAYA UPDATE (4 Dec 2026, v16) - APNI ALAG WINDOW (BROWSER NAHI)
- App ab Chrome/Edge ke tab mein nahi khulta. Apni alag "AK Song Generator" window khulti hai - na address bar, na tabs.
- Is window ka apna alag profile hai (aapka browser, history, sign-in se koi lena dena nahi) aur iska internet poora band hai.
- Window band karo = app band (engine bhi). Adhoori job agli baar wahin se chalegi.
- Remix Studio bhi alag window mein khulta hai.
- 127.0.0.1 = aapka apna PC. Ye internet nahi hai - wifi band karke bhi app poora chalega.

NAYA UPDATE (4 Dec 2026, v15) - 100% OFFLINE
- App ab chalte waqt ek bhi baar internet nahi chhoota. "Offline tala" laga hai: PC ke bahar koi connection ho hi nahi sakta,
  sirf isi PC ke andar (127.0.0.1) app aur music engine baat karte hain. Koi upload, update check ya tracking nahi.
- Google Fonts hata diye (app aur Remix Studio dono) - ab Windows ke apne font.
- Voice Over ki awaazein ab chalte waqt download nahi hoti - sab install mein hi aa jaati hain.
- Voice Clone / Stems / Word Check sirf PC mein rakhe model se chalte hain (HF offline mode).
- Gradio ka "Use via API" / "Built with Gradio" footer hata diya.
- Internet sirf EK BAAR chahiye: pehli install par AI models (~8 GB) aate hain. Purana folder chunoge to wo bhi nahi.

NAYA UPDATE (2 Dec 2026, v14) - APNI DHUN (DHUN SHEET)
- Create screen par "Dhun sheet" (khulne wala dabba): apni dhun ki sheet paste karo - Scale, BPM, Taal, Chords aur har lyric line ke sur.
  Format har baar alag ho to bhi chalega. App samajhta hai:
  Sargam: Sa Re Ga Ma Pa Dha Ni (ya सा रे ग म प ध नि). Sa' = upar ka Sa, .Ni ya Ni, = neeche ka, re(k) = komal, Ma(t) = tivra, - = sur lamba, | = naya bar.
  Western notes: C4 D#4 A5 Bb3.  "Sa = G | Re = A ..." wali line se sahi sur.  Chords: (G -> Em), "Chord Progression: G Em C D".
- Lyric line ke neeche uske sur likho. Lyrics box ki line sheet ki line se milti hai to wahi dhun; Verse Pattern di ho to verse mein wo.
- "Samjho + dhun suno": app batata hai kya samjha aur dhun baja ke sunata hai (piano jaisa + chords + halka beat).
- Gaana banate waqt ye guide dhun engine ko jaati hai aur AI usi dhun, chords, speed par gaata hai.
  "Dhun kitni pakki": Halki / Medium / Pakki. Pakki = dhun zyada waisi hi (awaaz thodi kam natural ho sakti hai). Pehle Medium try karo.
- Sheet di ho to Variety band - AI apni taraf se sur / speed nahi badalta. Sur/Scale/Raag khud chuna ho to wahi rehta hai.
- Gaane ki length dhun se banti hai (har lyric line ~2 bar).
- DHYAN: AI dhun ko "lagbhag" follow karta hai (100% note-to-note nahi). Achha na lage to Dhun number badlo ya Pakki karo.

NAYA UPDATE (2 Dec 2026, v13) - SUR-TAAL APNE SHABDON MEIN
- Create screen par naya box "Sur-Taal apne shabdon mein": jaisa mann ho waisa likho, app samajh ke Sur / Scale / Raag / Taal / Speed khud bhar deta hai.
  Misaal: "raag yaman, dadra taal, dheema, sa C#"  |  "A minor, keherwa, 90 bpm"  |  "bhairavi bhajan, kaali 2"  |  "यमन राग दादरा धीमा"
- "Samjho" dabao (ya box se bahar click karo) -> neeche likha aata hai "Samjha: Raag Yaman | Taal Dadra | ..." aur khane bhar jaate hain. Chaaho to badal lo.
- Samjho dabana bhool gaye to bhi gaana banate waqt box padha jaata hai (sirf Auto wale khane bharta hai, aapka chuna nahi badalta).
- Samajhta hai: 14 raag, sab taal (keherwa, dadra, teentaal, rupak, jhaptaal, ektaal, deepchandi, bhajani, garba, bhangra, 4/4, 3/4, 6/8),
  speed (bahut dheema, dheema, medium, tez, bahut tez, dance, "90 bpm"), Sa (C#, "sa D", kaali 2, safed 5, Bb), major/minor, Am.
- DHYAN: "sa re ga ma..." jaisi note-by-note dhun engine nahi bajata - raag / scale se wahi rang aata hai.
- Box khali chhodo to sab pehle jaisa (Auto).
- Setup fix: v12 ka setup "Next" ke baad atak jaata tha (purana app band karte waqt khud ko band kar raha tha) - ab theek.

NAYA UPDATE (2 Dec 2026, v12) - GAANA AB MAN PASAND
- Sur (Sa), Scale, Raag, Taal, Speed (BPM) ab seedhe Create screen par (pehle More options mein chhupe the).
  Neeche live line dikhti hai: "Engine ko pakka jayega: Sur A minor | Taal Dadra | BPM 75".
- Raag ab sach mein lagta hai: raag chuna aur Sur Auto hai to app khud ek Sa chun ke raag ka major/minor engine ko PAKKA bhejta hai
  (pehle sirf shabd jaata tha, AI aksar bhool jaata). Saath mein tanpura, meend, gamak ka rang bhi.
- Description mein "raag yaman" likha to Raag box apne aap lag jaata hai.
- Raag aur Scale ulte chune (jaise Bhairavi + Major) to DHYAN message - aapka Scale rakha jaata hai.
- Taal ab tabla ke saath saaf maanga jaata hai. Rupak / Jhaptaal / Deepchandi engine mein setting nahi - sirf shabdon se (lagbhag).
- "Apna BPM" box sirf tab dikhta hai jab Speed = "Main khud likhunga".
- NAYA "AI kitna maane":
  Meri baat maano (Strict) = AI apni taraf se koi saaz / awaaz / badlaav nahi jodta, kam randomness. Jaisa likha waisa gaana.
  Balanced = pehle jaisa (Variety). AI ko aazadi = naye idea, zyada alag dhun.
- NAYA "Dhun number": pasand aayi dhun pakdo. "Pichle gaane ki dhun" dabao -> number lag jaata hai ->
  Same number + same settings = bilkul wahi gaana. Chhota badlaav (saaz, Negative) = milta-julta.
  Lyrics / BPM / Raag badle to dhun bhi badlegi - wahi dhun rakhni ho to Song Edit tab use karo. -1 = har baar nayi dhun.
- Raag chuna aur Desi Style band hai to app Desi Style ON karne ki salah deta hai.

NAYA UPDATE (30 Nov 2026, v11) - GAANA AB POORA BANEGA
- Problem tha: lambi lyrics (20+ line) par gaana 3 min par kat jaata tha - aakhri lines aur ending gayab, aur fade out aakhri shabd daba deta tha.
- Ab length lyrics ke hisaab se 5 min tak apne aap badhti hai ("Lyrics lambi ho to length khud badhao" ON rehne do).
- Aakhri line ke baad 15 sec ending/outro ki jagah hamesha milti hai.
- Agar phir bhi gaana aakhir tak chal raha ho (natural ending nahi aayi), app DHYAN message deta hai aur fade chhota rakhta hai taaki aakhri shabd na dabe.
  Tab Song Edit > "Gaana aage badhao (Extend)" se 20-30 sec (aur baaki lines) jodo.
- Purane adhoore gaane bhi isi Extend se poore kar sakte ho - baaki lines Extend box mein likho.
- Song Edit ke Start/End slider ab 8 min tak.

NAYA UPDATE (25 Nov 2026, v10) - NEGATIVE BOX
- Song description ke theek neeche 'Negative - ye NAHI chahiye' box: jo nahi chahiye wo likho (rap, autotune, lofi beat, edm, female vocal).
  Ye AI ko us taraf jaane se rokta hai - 100% guarantee nahi, par kaafi farak padta hai.

NAYA UPDATE (25 Nov 2026, v9) - GAANA AUR SAAF
- Length ab default 3 min (full song).
- Lyrics ki safai apne aap: (English direction) aur [Male]/[Female]/[soft piano] jaise tag hat jaate hain, taaki AI unhe gaaye nahi aur ek hi lead awaaz rahe.
  Sirf ye tag likho: [intro] [verse] [chorus] [bridge] [inst] [outro]. Bracket mein Hindi shabd (o re piya) gaaye jaate hain - backing ke liye.
- Style box mein lamba sentence likha to app use chhote tags mein badal deta hai (saal, 'immortal' jaise shabd hatate hain).
- Orchestral / classical / ghazal / ballad maangne par pop-lofi snap beat apne aap mana (negative) ho jaati hai.
- Roman Hindi ke 100+ aam shabd sahi uchchaaran ke saath (zamane, toofan, mehal, sahara, sapno...).
- Lyrics 3 min se chhoti ho to beech mein music break [inst] judta hai - aakhir mein loop nahi chalega. Achhe 3 min gaane ke liye ~16-20 line likho.
- Aakhir ka khaali hissa kat-ta hai aur gaana narm fade out se khatam hota hai.
- Note: Steps 60-80 wali salah is app pe laagu nahi - turbo model 8 steps ke liye bana hai, zyada steps se behtar nahi hota.

NAYA UPDATE (17 Nov 2026, v8) - XL QUALITY
- Quality mein naya "XL (sabse best)": bada 4B model, awaaz aur music dono kaafi behtar.
- Sirf graphics card wale PC ke liye (NVIDIA / AMD / Intel, 12 GB+ VRAM). Bina card ke bahut slow.
- Kaise: 4_XL_DOWNLOAD.bat chalao (~5.3 GB, ek baar) -> app dobara kholo -> Quality = XL.
- XL ke saath Desi Style (RagaLoRA) apne aap band rehta hai (wo sirf normal model ke liye bana hai).
- Client ko bechte waqt: jiske PC mein graphics card ho, use XL download karwa do. Baaki ke liye Best mode.

NAYA UPDATE (17 Nov 2026, v7)
- Engine se gaana seedha WAV 24-bit mein aata hai, phir master - pehle MP3 do baar encode hota tha (quality girti thi).
- Shift 3.0 ab music banne wale step tak pahunchta hai, aur Exact Lyrics mode mein bhi clear-vocals caption lagta hai.
- Gaane ke beech 4+ sec ka sannata ho to app time ke saath batata hai, taaki Song Edit se theek kar sako.

NAYA UPDATE (17 Nov 2026)
- Gaana ab max 3 min (Auto length bhi 3 min se upar nahi jaati).
- Save sirf gaane ke naam se: "AK SONGS\<Gaane ka naam>\<Gaane ka naam>.wav" aur outputs\<Gaane ka naam>.wav.
  Same naam dobara bane to "<naam> (2)". Rename karne par folder aur audio file dono ka naam badalta hai.
- Saaf, chamakdaar mix: auto master mein halka EQ (bass ka mud kam, vocals aage, upar chamak). Band karna ho to AK_NO_TONE=1.
- Engine ko shift 3.0 bheja jaata hai (Turbo ke liye recommended) + caption mein "clear upfront vocals" - awaaz kam dabti hai.
- App pehle se khula ho aur 2_START.bat dobara dabao to crash nahi hoga, seedha browser mein khul jayega.

NAYA UPDATE (10 Nov 2026) - VOICE OVER
- Naya "Voice Over" tab (Create ke baad).
- AI awaaz: script likho -> awaaz chuno (Hindi: 2 female + 2 male; English US/UK: female + male; Urdu: male) -> Speed -> "Voice Over banao".
  Roman Hinglish likho to app Hindi script mein badal deta hai, English shabd (offer, sale, call) English hi rehte hain.
  "Preview - AI kya bolega" dabao, wahin theek karo. Khali line = lamba pause, [pause 2] = 2 sec ruko.
- Meri awaaz: mic se record karo ya file do, permission tick -> app awaaz saaf karta hai (sannata kat-ta, volume barabar).
- Background music: "Meri Songs" ka koi bhi gaana, ya apna MP3/WAV, ya bina music.
  Auto ducking: awaaz aate hi music apne aap dheema. Music volume, intro, tail, fade out, repeat - "Mix settings" mein.
- Output: MP3 (192 kbps) + "Sirf awaaz" WAV, Desktop ke "AK VOICEOVERS" folder mein. Sab offline.
- Pehli baar update ke baad app ~155 MB voice models download karega (sirf ek baar, internet chahiye).
- AI voice over client ko dete waqt batana ki ye AI generated hai. Sirf apni / permission wali awaaz.

NAYA UPDATE (4 Nov 2026)
- Har Create par sirf EK gaana banta hai (2-3 versions band).
- Simple mode mein bhi gaana awaaz (vocals) ke saath banega; AI lyrics khali aaye to ek baar dobara likhwata hai.
- "Meri awaaz" ab seedha Create button ke upar hai:
  1) "Kiski awaaz mein gaana?" se saved voice chuno, YA
  2) "+ Nayi awaaz" kholo, 20-30 sec saaf recording do, permission tick lagao,
     naam likh ke "Voice save karo" (save na karo to bhi Create chal jaata hai).
  3) Khali chhodo to AI ki apni awaaz.
- Sirf apni ya permission wali awaaz use karein.

AK SONG GENERATOR  (Suno jaisa, offline, aapke PC par)
Produced by AK MEDIA

NAYA INTERFACE (Suno jaisa)
- Create tab: upar Simple / Custom.
  Simple = sirf "Song description" likho (jaise: sad hindi song, piano, female vocals) -> Create. Lyrics AI likhega.
  Custom = apni Lyrics + "Style of music" likho -> Create.
- Instrumental, Language, Genre, Length, Quality seedhe Create ke paas.
- Baaki sab (Voice, Style reference, Sur/Taal, Lyrics accuracy, Pro) "More options" mein band rehta hai.
- Right side: bane gaane + Meri Songs list. Library / Edit / Queue / Settings alag tabs mein.
- MP3 par koi label / tag nahi lagta.

KYA KARTA HAI
- Ad jingle, Bollywood style gaana, Sufi, wedding song, film BGM (thriller, action, horror, emotional), Reel lo-fi beat.
- Hindi, English, Punjabi, Marathi, Urdu, Tamil, Telugu, Bengali vocals.
- Lyrics khud likho, ya khali chhodo to AI likhega. "Sirf music" tick karo to bina awaaz ka BGM.
- 15 sec se 3 min tak. 1 se 3 versions ek saath.
- Output: outputs\ folder mein MP3 (192 kbps) + lyrics .txt

INSTALL (sirf ek baar, internet chahiye, ~7.4 GB)
1. Zip ko kisi folder mein extract karo (jaise D:\AK_Music_Studio). Desktop/Downloads se better D: drive.
2. 1_INSTALL.bat double click. Windows "Visual C++" ke liye Yes pooche to Yes dabao.
3. Download beech mein ruk jaye to 1_INSTALL.bat dobara chalao, wahin se aage chalega.

ROZ KA USE
- 2_START.bat double click -> browser mein http://127.0.0.1:7864 khulega.
- Type chuno, detail likho (English best), language, length -> MUSIC BANAO.

SPEED (16 GB RAM, CPU)
- Pehli baar model load: 1-2 minute extra.
- Fast mode: 30 sec jingle approx 3-10 minute (PC ki speed par depend).
- Best mode: zyada behtar awaaz, approx 2 guna time.
- Graphics card (AMD/Intel/NVIDIA, Vulkan) ho to engine khud use karega aur bahut fast hoga.

TIPS
- Lyrics mein tags: [verse], [chorus], [bridge], [outro]
- Hindi lyrics Devanagari mein likhoge to pronunciation better aata hai.
- Ek hi prompt ke 2-3 versions banao, best chuno.
- Kisi real singer ka naam ya kisi film ke gaane ki copy prompt mein mat likho.

SAHI UCHCHAARAN / EXACT LYRICS (naya)
- EXACT LYRICS (default ON): aapki lyrics bilkul waise hi gaayi jaati hain, AI ek bhi shabd nahi badalta.
- Roman Hinglish likho to app use Hindi script (Devanagari) mein badal deta hai - "Preview banao" dabake dekho, wahin edit karo.
- "Galat bole to yahan sahi likho": har line mein  shabd = kaise bolna hai  (jaise: pyaar = प्यार).
- Length "Auto": lyrics ke hisaab se length khud set hoti hai. Chhoti length = shabd chhootte hain.
- Word Check: gaana banne ke baad app use sun ke chhoote/galat shabd LAAL dikhata hai (CPU par 1-2 min extra).
- Sur aur Taal ab main screen par hain.
- Saare text box apne aap save hote hain. Galti se mit gaya to "Pichla text wapas lao" dabao.

NAYA (Nov 2026)
- Gaana banao: upar 3 cheezein - Add Voice, Add Style, Lyrics. SAB optional. Jo khali chhodoge, AI khud bharega;
  banne ke baad us box par [AUTO: ...] likha aata hai aur final values "About Song" box mein (copy karke dobara use karo).
- Add Voice / Meri saved voices: recording do, permission tick karo, naam do -> "Voice save karo". Agli baar list se chuno, turant lag jaati hai.
  Suno, naam badlo, delete (pehle poochta hai). Nayi awaaz save karne ke liye permission tick zaroori hai.
- Meri Songs: har bana gaana apne aap Desktop ke "AK SONGS" folder mein save (audio + lyrics + settings + seed + word match).
  Play, naam badlo, Download, "Settings wapas lao" (wahi settings se dobara / thoda badal ke), Delete (pehle poochta hai).
  Folder Settings mein badal sakte ho.
- Song Edit: Meri Songs ka gaana chuno -> "Word check (timing ke saath)" -> laal line / shabd par click -> (chaho to line ka text
  theek karo) -> "Ye hissa dobara banao". 2 takes milte hain, jo achha lage rakho = naya version (V2, V3...). Baaki gaana bilkul wahi
  rehta hai. "Music badlo": mood / instruments / tags badlo, chuna hissa ya poora gaana. Undo aur Version A/B compare.
  Sirf isi app ke banaye gaane edit hote hain (upload kiye gaane nahi).
- Job Queue: har gaana / edit line mein chalta hai, settings disk par. Engine crash / atke to app engine restart karke 3 baar koshish
  karta hai. App ya PC band ho gaya to agli baar kholte hi job jahan ruka tha us step se dobara chalti hai (poore bane takes rakhe jaate
  hain; beech mein ruka step - jaise music banna - wahi step shuru se dobara banta hai).

LICENSE
- Voice Over: sherpa-onnx (Apache 2.0) + Kokoro-82M v1.0 (Apache 2.0, commercial use allowed) + Piper Urdu fasih (MIT).
- ACE-Step 1.5 model: MIT license, commercial use allowed (client ads, films).
- acestep.cpp engine: MIT.
- Word Check: faster-whisper (MIT) + Whisper small model (MIT).
- AI music ko client ko dete waqt batana ki ye AI generated hai (India IT Rules 2026 AI labelling).

PORTS: App 7864, engine 7865 (sirf aapke PC par, bahar kuch nahi jaata).
Note: Ye app sandbox (Linux) par test hui hai, asli Windows par abhi test nahi hui.

TIPS
- Best result ke liye apni lyrics khud likho (Hindi Devanagari mein best, Roman bhi chalega). Khali chhodoge toh AI khud likhega, par kabhi kabhi lyrics ajeeb ya doosri bhasha mein aa sakti hain.
- Quality "Best" (1.7B LM) chuno, Fast se behtar lyrics aur structure milta hai.
- Style Mix: 4 vocal styles + 4 music styles + 10 instruments tak. 4-6 instruments sabse clean.
- Styles sirf vibe ke naam hain - kisi singer ki awaaz copy nahi hoti.

IS GAANE SE INSPIRE KARO (naya)
- Pasand ka gaana (MP3 / WAV / M4A) upload karo. App offline sunke BPM, Sur (Sa), Major/Minor, energy, mood, style,
  instruments (andaza) aur awaaz (male/female, andaza) nikalta hai aur saare boxes bhar deta hai. Sab badal sakte ho.
- Inspiration strength: Halka (default) / Medium / Zyada. Engine ko gaane ka sirf overall sound/tone jaata hai
  (vocals hata ke). Dhun, lyrics ya singer ki awaaz copy nahi hoti. Lyrics hamesha aapki apni.
- Uploaded file analysis ke turant baad mita di jaati hai.
- Sirf vibe/style li jaati hai. Original gaane ki dhun, lyrics ya singer ki awaaz copy nahi hogi; commercial use se pehle check karo.

SONG KE BAARE MEIN (ABOUT SONG) (naya)
- Saari settings ek text box mein: "Sur: C# / Scale: minor / Raag: Yaman / Taal: Keherwa / BPM: 92 / Mood: romantic, sad ..."
- Koi bhi setting badlo, box khud update hota hai. "Copy" dabake kahin bhi save karo.
- Purana text paste karke "Fields mein bharo" dabao - saari settings wapas. Hindi/English keys, koi bhi order chalega;
  na pehchaane shabd "Tags" mein chale jaate hain.

Desktop shortcut: 3_SHORTCUT.bat par double-click karo.
