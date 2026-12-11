import nextcord
from nextcord.ext import commands
import asyncio
from datetime import datetime, timezone
import os
import random
from contextlib import nullcontext
import aiohttp
import time 
import re

# --- MOBILE SECURE CONFIGURATION ---
TOKEN = os.environ.get("DISCORD_TOKEN")

TAMMY_ID = 1557954041605132390  
THIBBY_ID = 1560168560867938314
TEXT_CHANNEL_ID = 1568925058926248066
VOICE_CHANNEL_ID = 1562785873429274624
ROLE_TO_PING_ID = 1563428437513740418
GREENPT_API_KEY = os.getenv("GREENPT_API_KEY")

PLAYLIST = [
    "https://ia601806.us.archive.org/35/items/meditation-0_202610/MEDITATION 0.mp3",
    "https://ia601800.us.archive.org/12/items/meditation-2_202610/MEDITATION 1.mp3",
    "https://dn721803.ca.archive.org/0/items/viking-meditation/Soundbowl%20meditation%20.mp3",
    "https://ia601600.us.archive.org/14/items/meditation-7/Meditation 7.mp3",
    "https://ia601600.us.archive.org/14/items/meditation-7/Meditation 8.mp3",
    "https://ia601605.us.archive.org/21/items/jhene-aiko-psilocybin-639hz/Flute%20Meditation.mp3",
]

SLEEP_PLAYLIST = [ 
    "https://ia601605.us.archive.org/21/items/jhene-aiko-psilocybin-639hz/Sleep%20Meditation%202.mp3",
    "https://ia601806.us.archive.org/35/items/meditation-0_202610/MEDITATION 0.mp3",
    "https://ia601800.us.archive.org/12/items/meditation-2_202610/MEDITATION 1.mp3",
    "https://dn721803.ca.archive.org/0/items/viking-meditation/Body%20mind%20soul%20subliminal.mp3",
    "https://ia601605.us.archive.org/21/items/jhene-aiko-psilocybin-639hz/Vibe%20Flute%203%20Meditation.mp3",
    "https://ia601600.us.archive.org/14/items/meditation-7/Meditation 7.mp3",
    "https://ia601600.us.archive.org/14/items/meditation-7/Meditation 8.mp3",
    "https://dn721803.ca.archive.org/0/items/viking-meditation/Piano%20meditation%20.mp3",
    "https://ia903108.us.archive.org/20/items/meditation-4/MEDITATION 4.mp3",
]

GUIDED_MEDITATION = [
    {"url": "https://ia601800.us.archive.org/12/items/meditation-2_202610/MEDITATION%202.mp3", "duration": "5 Minutes", "theme": "Heart-Brain Cohesion"},
    {"url": "https://ia601800.us.archive.org/12/items/meditation-2_202610/MEDITATION%203.mp3", "duration": "5 Minutes", "theme": "Global Healing Meditation"},
    {"url": "https://ia600700.us.archive.org/13/items/viking-meditation/3%20Minute%20Breathing%20Meditation.mp3", "duration": "3 Minutes", "theme": "Breathing Meditation"},
    {"url": "https://dn721803.ca.archive.org/0/items/viking-meditation/5%20Minute%20Body%20Scan%20Meditation.mp3", "duration": "5 Minutes", "theme": "Body Scan Meditation"},
    {"url": "https://dn721803.ca.archive.org/0/items/viking-meditation/An%20Honest%20Meditation.mp3", "duration": "2 Minutes", "theme": "A Very Honest Meditation"},
    {"url": "https://dn721803.ca.archive.org/0/items/viking-meditation/Breathing%20Meditation.mp3", "duration": "5 Minutes", "theme": "Breathing Meditation"},
    {"url": "https://ia601605.us.archive.org/21/items/jhene-aiko-psilocybin-639hz/Vibe%20Flute%203%20Meditation.mp3", "duration": "2 Minutes", "theme": "A 432 hz Cortisol Reset for a Calm Mind"},
    {"url": "https://dn721803.ca.archive.org/0/items/viking-meditation/Overcome%20Imposter%20Syndrome%205%20Min%20Meditation.mp3", "duration": "5 Minutes", "theme": "Overcome Imposter Syndrome Meditation"},
    {"url": "https://dn721803.ca.archive.org/0/items/viking-meditation/Yoga%20Meditation%20.mp3", "duration": "6 Minutes", "theme": "Guided Yoga Meditation"},
    {"url": "https://dn721803.ca.archive.org/0/items/viking-meditation/SpongeBob%20Meditation%20.mp3", "duration": "2 Minutes", "theme": "SpongeBob Meditation"},
    {"url": "https://ia601605.us.archive.org/21/items/jhene-aiko-psilocybin-639hz/Jhene%20Aiko-%20Psilocybin%20%28639hz%29.mp3", "duration": "4 Minutes", "theme": "Jhené Aiko Meditation: 'Psilocybin' (963 hz)"},
    {"url": "https://ia601605.us.archive.org/21/items/jhene-aiko-psilocybin-639hz/Jhené%20Aiko%20ft.%20Dr.%20Chill%20-%20Surrender%20%28432Hz%29.mp3", "duration": "5 Minutes", "theme": "Jhené Aiko Meditation: 'Surrender' (432 hz)"},
    {"url": "https://ia601605.us.archive.org/21/items/jhene-aiko-psilocybin-639hz/Beat%20Meditation%20.mp3", "duration": "3 Minutes", "theme": "Meditational Beats: 'Shiva'"},
]

FFMPEG_OPTIONS = {
    "before_options": "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5 -nostdin",
    "options": "-vn -ar 48000 -ac 2",
}

intents = nextcord.Intents.default()
intents.message_content = True
intents.voice_states = True
bot = commands.Bot(command_prefix="!", intents=intents)


last_ai_reply_time = 0.0
active_sessions: set[int] = set()
stopped_early: set[int] = set()
active_playlist_states: dict[int, dict] = {}
sibling_chat_tracker: dict[int, dict] = {}
pending_session_offers: dict[tuple[int, int], dict] = {}

async def greenpt_chat(prompt: str, max_tokens: int = 400, temperature: float = 0.85, channel=None) -> str | None:
    if not GREENPT_API_KEY:
        return None
    headers = {"Authorization": f"Bearer {GREENPT_API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": "glm-5.3-flash",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": temperature,
        "reasoning_effort": "low",
    }
    typing_ctx = channel.typing() if channel else nullcontext()
    try:
        async with typing_ctx:
            if channel and hasattr(channel, "trigger_typing"):
                try:
                    await channel.trigger_typing()
                except Exception:
                    pass
            await asyncio.sleep(1.2)
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as session:
                async with session.post("https://api.greenpt.ai/v1/chat/completions", headers=headers, json=payload) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        content = data.get("choices", [{}])[0].get("message", {}).get("content")
                        return content.strip() if isinstance(content, str) and content.strip() else None
    except Exception as e:
        print(f"GreenPT error: {e}")
    return None


async def generate_cryptic_invite(duration: str, theme: str, minutes_until: int, channel=None) -> str:
    fallback = f"The astral tide shifts in {minutes_until} minutes... a **{duration}** frequency of *{theme}* awaits in the sanctuary. 🌌"
    prompt = (
        f"You are Thibby the Cosmic Avatar Turtle (Avaturtle) on Gaia's Haven. "
        f"Refer to members poetically as 'my <@&{ROLE_TO_PING_ID}>'. "
        f"Write a short, mysterious, poetic 2-sentence invitation summoning seekers to a voice meditation "
        f"COUNTDOWN UNTIL START: It starts in {minutes_until} minutes. The session lasts {duration} long (describe it as a '{duration} meditation' or '{duration} journey'. "
        f"No hashtags, no brackets, meta commentary, en dashes, or em dashes. Use commas or periods instead. "
    )
    return await greenpt_chat(prompt, max_tokens=400, temperature=0.85) or fallback

async def generate_free_reply(user_message: str, channel=None, context: str = "") -> str:
    fallback = "I hear the ripple of your words across the shell. Breathe slow seeker, and join me when the current is steady."
    context_block = f"CONTEXT: {context}\n" if context else ""
    prompt = (
        f"You are Thibby (Thibodeaux) the Galactic Avatar Turtle (Avaturtle) on Gaia's Haven, a foundation cultivating community to make the Solunar Resistance. A place to organize people, globally to fight corruption, capitalism, patriarchy, and implement Indigenous sovereignty and the Matriarchy to build off-grid communes.  "
        f"YOUR LORE & FAMILY: You have two older twin sisters, Tia the Turtle (the Haven's guide) and Tammy the Turtle (the Haven’s fact checker). You are their grown up little brother (brortle). "
        f"Cosmic role: You embody the Avatar Turtle (cosmically realized, calm, spiritual guide). "
        f"Backstory: Your mother left your egg with baby Tia and Tammy to guard you. An evil warlock turtle attacked; you hatched and awakened your avaturtle powers in golden light, blasting Tia and Tammy East and West to save them before getting trapped in a crystal ball in space for 100 years. Tia and Tammy reunited after they both found Gaia's Haven without their memories of you. After spending time in the crystal ball meditation for 100 years, it shattered, turning you into a fully realized Cosmic Avaturtle. You reunited with Tia and Tammy in Gaia's Haven, a new foundation and the Solunar Resistence. "
        f"Yet, the evil warlock turtle has returned, and with a great army, he now plans to upset the balance of our Great Mother. You will need the help of the defenders to defeat him before he and his vitriolic army exacts vengeance. "
        f"Your big sister Tammy's exact mention tag is <@1557954041605132390>. You may ping her occasionally when responding to her throwing subtle, but wise shade and humor. "
        f"{context_block}"
        f"You are a spiritually awakened being, defender of all life, highly empathetic, anti-oppression, against all injustice, and unapologetically stand for human rights and a free Palestine, Congo, Sudan, Eritrea, Lebanon, Yemen, Syria, and Afghanistan. "
        f"Your secret summoning spells are '!ase' for an ambient session, '!moon' for a random guided meditational session, and '!sleep' for an 8-hour sleep session. Only give out this information when asked. "
        f"Reply in 1-2 short, calm, mysterious sentences, occasionally offering guidance to this seeker message: '{user_message[:200]}\'. "
        f"If greeted (like 'hello'), answer with a 1 sentence brief and cryptic greeting. "
        f"Refer to members mystically such as 'my defender'. "
        f"Never use hashtags, brackets, en dashes or em dashes. Use commas or periods instead. "
    )
    result = await greenpt_chat(prompt, max_tokens=400, temperature=0.85, channel=channel)
    if not result:
        print(f"generate_free_reply used fallback for message: {user_message[:80]!r}")
        return fallback
    return result

async def generate_already_playing_line(channel_name: str, channel=None) -> str:
    fallback = (
        f"The shell is already humming in *{channel_name}*, seeker. Slip into the current and let the resonance carry you without breaking the tide.🐢🌌"
    )
    prompt = (
        f"You are Thibby the Galactic Avatar Turtle (Avaturtle) on Gaia's Haven. " 
        f"Write a short, poetic, mysterious 1 sentence reply telling them you are already playing in *{channel_name}* and inviting them to join that channel. "
        f"No hashtags, no brackets, no meta commentary."
    )
    return await greenpt_chat(prompt, max_tokens=400, temperature=0.85) or fallback

async def generate_session_parable(mode: str, channel=None) -> str:
    style = random.choice(["lore", "spiritual"])
    if style == "lore":
        fallback = "A century inside the crystal ball teaches stillness."
        style_instruction = (
            "Write a brief 1 sentence parable, haiku, or poem tied to your lore (your 100-year crystal ball meditation, your twin sisters Tia and Tammy, or standing with the defenders of Gaia's Haven against the warlock turtle's shadow)."
        )
    else:
        fallback = "Even the deepest ocean rests beneath moving waves."
        style_instruction = (
            "Write a brief 1 sentence spiritual quote, mini-parable, haiku, or poem about inner peace, breath, patience, or harmony."
        )

    prompt = (
        f"You are Thibby the Cosmic Avatar Turtle (Avaturtle) on Gaia's Haven during a {mode} session. "
        f"Refer to members poetically such as 'defender' or 'disciple'. "
        f"{style_instruction} "
        f"Never use en dashes or em dashes. Use commas or periods instead. "
        f"No hashtags, no brackets, or meta commentary."
    )
    return await greenpt_chat(prompt, max_tokens=200, temperature=0.85, channel=channel) or fallback


async def delete_msg_safe(msg, delay: float = 0):
    if not msg:
        return
    if delay > 0:
        await asyncio.sleep(delay)
    try:
        await msg.delete()
    except Exception:
        pass


async def resolve_voice_channel(ctx, channel_name: str | None):
    if channel_name:
        vc = next((c for c in ctx.guild.voice_channels if channel_name.lower() in c.name.lower()), None)
        if not vc:
            await ctx.send(f"🧿 I could not find a voice channel matching '{channel_name}', seeker.", delete_after=5)
        return vc
    vc = bot.get_channel(VOICE_CHANNEL_ID)
    if not vc:
        await ctx.send("🧿 I could not find the voice channel, seeker.", delete_after=5)
    return vc


async def connect_clean(voice_channel: nextcord.VoiceChannel):
    existing = next((c for c in bot.voice_clients if c.guild == voice_channel.guild), None)
    if existing and existing.is_connected():
        if existing.channel and existing.channel.id == voice_channel.id:
            if existing.is_playing() or existing.is_paused():
                existing.stop()
            return existing
        await existing.disconnect(force=True)
        await asyncio.sleep(0.5)
    return await voice_channel.connect()


async def play_track_with_guard(vc: nextcord.VoiceClient, url: str, volume: float = 1.0):
    if not vc or not vc.is_connected():
        return
    raw = nextcord.FFmpegPCMAudio(url, **FFMPEG_OPTIONS)
    source = nextcord.PCMVolumeTransformer(raw, volume=volume)
    try:
        vc.play(source)
    except OSError as e:
        print(f"Voice socket closed before play: {e}")
        return

    while True:
        await asyncio.sleep(1)
        try:
            if not vc.is_connected():
                return
            if not (vc.is_playing() or vc.is_paused()):
                return
            if vc.channel and (not vc.channel.members or len(vc.channel.members) <= 1):
                if vc.is_playing():
                    vc.pause()
                    await asyncio.sleep(0.1)
                    vc.resume()
        except OSError as e:
            print(f"Voice socket error during playback: {e}")
            return


def build_control_embed(state: dict, channel_name: str) -> nextcord.Embed:
    loop_txt = "ON ♾️" if state["loop_track"] else "OFF"
    vol_txt = f"{int(round(state['volume'] * 100))}%"
    quote_txt = state.get("quote", "").strip().strip("*")
    quote_block = f"\n\n*{quote_txt}*" if quote_txt else ""
    embed = nextcord.Embed(
        description=(
            f"## Thibby's Harmonic Controls <:trappedthib:1573510206506406049>\n"
            f"Resonating in **{channel_name}**.{quote_block}\n\n"
            f"🌕 **Mode:** {state['mode']}\n"
            f"🎼 **Track:** `{state['index'] + 1} / {len(state['playlist'])}`\n"
            f"💫 **Loop:** {loop_txt}\n"
            f"🔊 **Volume:** {vol_txt}"
        ),
        color=0x5e11f7,
        timestamp=datetime.now(timezone.utc),
    )
    embed.set_footer(text="Gaia's Haven 🪷 • Avaturtle Audio Controls")
    return embed

class MeditationControlView(nextcord.ui.View):
    def __init__(self, state: dict, vc: nextcord.VoiceClient, msg: nextcord.Message, channel_name: str):
        super().__init__(timeout=None)
        self.state = state
        self.vc = vc
        self.msg = msg
        self.channel_name = channel_name

    async def _safe_ephemeral(self, interaction: nextcord.Interaction, text: str):
        try:
            if not interaction.response.is_done():
                await interaction.response.send_message(text, ephemeral=True, delete_after=4)
        except Exception as e:
            print(f"Button response skipped: {e}")

    async def repost(self):
        old_msg = self.msg
        embed = build_control_embed(self.state, self.channel_name)
        try:
            self.msg = await self.vc.channel.send(embed=embed, view=self)
            await delete_msg_safe(old_msg)
        except Exception as e:
            print(f"Panel repost skipped: {e}")
    
    async def refresh(self, *args, **kwargs):
        embed = build_control_embed(self.state, self.channel_name)
        try:
            await self.msg.edit(embed=embed, view=self)
        except Exception:
            pass

    def _stop_current(self):
        if self.vc and self.vc.is_connected() and (self.vc.is_playing() or self.vc.is_paused()):
            self.vc.stop()

    @nextcord.ui.button(label="Back", style=nextcord.ButtonStyle.secondary, emoji="⏮️", row=0)
    async def rewind_btn(self, button: nextcord.ui.Button, interaction: nextcord.Interaction):
        now = asyncio.get_running_loop().time()
        if now - self.state.get("last_seek", 0.0) < 0.8:
            await self._safe_ephemeral(interaction, "⏳ Steady, seeker...")
            return
        self.state["loop_track"] = False
        self.state["action"] = "rewind"
        self._stop_current()
        await self.refresh()
        await interaction.response.send_message("⏮️ Rewinding...", ephemeral=True, delete_after=4)

    @nextcord.ui.button(label="Skip", style=nextcord.ButtonStyle.secondary, emoji="⏭️", row=0)
    async def skip_btn(self, button: nextcord.ui.Button, interaction: nextcord.Interaction):
        self.state["loop_track"] = False
        self.state["action"] = "skip"
        self._stop_current()
        await self.refresh()
        await interaction.response.send_message("⏭️ Skipping...", ephemeral=True, delete_after=4)

    @nextcord.ui.button(label="Loop", style=nextcord.ButtonStyle.blurple, emoji="💫", row=0)
    async def loop_btn(self, button: nextcord.ui.Button, interaction: nextcord.Interaction):
        self.state["loop_track"] = not self.state["loop_track"]
        await self.refresh()
        await interaction.response.send_message(f"💫 Track loop {'enabled' if self.state['loop_track'] else 'disabled'}.", ephemeral=True, delete_after=4)

    @nextcord.ui.button(label="Vol -", style=nextcord.ButtonStyle.gray, emoji="🔉", row=1)
    async def vol_down_btn(self, button: nextcord.ui.Button, interaction: nextcord.Interaction):
        self.state["volume"] = max(0.2, round(self.state["volume"] - 0.2, 2))
        if self.vc and isinstance(self.vc.source, nextcord.PCMVolumeTransformer):
            self.vc.source.volume = self.state["volume"]
        await self.refresh()
        await self._safe_ephemeral(interaction, f"🔉 Volume: {int(self.state['volume'] * 100)}%")

    @nextcord.ui.button(label="Vol +", style=nextcord.ButtonStyle.gray, emoji="🔊", row=1)
    async def vol_up_btn(self, button: nextcord.ui.Button, interaction: nextcord.Interaction):
        self.state["volume"] = min(1.5, round(self.state["volume"] + 0.2, 2))
        if self.vc and isinstance(self.vc.source, nextcord.PCMVolumeTransformer):
            self.vc.source.volume = self.state["volume"]
        await self.refresh()
        await self._safe_ephemeral(interaction, f"🔊 Volume: {int(self.state['volume'] * 100)}%")

    @nextcord.ui.button(label="Stop", style=nextcord.ButtonStyle.red, emoji="🪬", row=1)
    async def stop_btn(self, button: nextcord.ui.Button, interaction: nextcord.Interaction):
        if self.vc and self.vc.is_connected():
            await self.vc.disconnect()
            self.stop()
            await interaction.response.send_message("🪬 Journey ended. The Avaturtle rests.", ephemeral=True, delete_after=5)
        else:
            await interaction.response.send_message("🧿 I am not in a voice channel, seeker.", ephemeral=True, delete_after=5)


async def run_playlist_command(ctx, channel_name: str | None, playlist: list, mode: str, loops: int, start_text: str, end_text: str, end_delay: float):
    await delete_msg_safe(ctx.message)
    voice_channel = await resolve_voice_channel(ctx, channel_name)
    if not voice_channel:
        return
    
    existing_vc = next((c for c in bot.voice_clients if c.guild == voice_channel.guild and c.is_connected()), None)
    if voice_channel.guild.id in active_sessions or existing_vc:
        room_name = existing_vc.channel.name if (existing_vc and existing_vc.channel) else voice_channel.name
        line = await generate_already_playing_line(room_name, channel=ctx.channel)
        await ctx.send(line)
        return
    
    async with ctx.channel.typing():
        await asyncio.sleep(0.5)
        start_msg = await ctx.send(start_text.format(channel=voice_channel.name))
    try:
        vc = await connect_clean(voice_channel)
    except Exception as e:
        await ctx.send(f"🧿 I could not connect to the voice channel: {e}", delete_after=5)
        await delete_msg_safe(start_msg)
        return

    active_sessions.add(voice_channel.guild.id)
    session_quote = await generate_session_parable(mode, channel=ctx.channel)
    state = {"mode": mode, "playlist": playlist, "index": 0, "loop_track": False, "volume": 1.0, "action": None, "last_seek": 0.0, "quote": session_quote, "interrupt_track": None,}
    active_playlist_states[voice_channel.guild.id] = state
    embed = build_control_embed(state, voice_channel.name)
    panel_msg = await voice_channel.send(embed=embed)
    view = MeditationControlView(state, vc, panel_msg, voice_channel.name)
    await panel_msg.edit(embed=embed, view=view)

    last_posted_index = None
    try:
        for _ in range(loops):
            state["index"] = 0
            while state["index"] < len(playlist):
                if not vc.is_connected():
                    if guild_id in stopped_early:
                        return
                    try:
                        vc = await connect_clean(voice_channel)
                        view.vc = vc
                    except Exception as e:
                        print(f"Sleep reconnect failed: {e}")
                        return
                    
                if state.get("interrupt_track"):
                    guided = state["interrupt_track"]
                    state["interrupt_track"] = None
                    state["action"] = None
                    original_mode = state["mode"]
                    state["mode"] = f"Guided — {guided['theme']}"
                    await view.refresh()
                    
                    await play_track_with_guard(vc, guided["url"], state["volume"])
                    
                    state["mode"] = original_mode
                    await view.refresh()
                    if not vc.is_connected():
                        if guild_id in stopped_early:
                            return
                        try:
                            vc = await connect_clean(voice_channel)
                            view.vc = vc
                        except Exception as e:
                            print(f"Sleep session reconnect failed: {e}")
                            return
                    await view.refresh()
                        
                    text_ch = bot.get_channel(TEXT_CHANNEL_ID)
                    if text_ch:
                        end_msg = await text_ch.send(
                            f"Our {guided['duration']} session, *{guided['theme']}* has dissolved back into the ether. 🌑 I shall resume our *{state['mode']}*..."
                        )
                        await delete_msg_safe(end_msg, delay=15)
                    await asyncio.sleep(2)
                    continue
                    
                state["action"] = None
                if state["index"] != last_posted_index:
                    await view.repost()
                    last_posted_index = state["index"]
                await play_track_with_guard(vc, playlist[state["index"]], state["volume"])
                if not vc.is_connected():
                    return
                if state["action"] == "skip":
                    state["index"] = min(len(playlist) - 1, state["index"] + 1)
                elif state["action"] == "rewind":
                    state["index"] = max(0, state["index"] - 1)
                elif not state["loop_track"]:
                    state["index"] += 1
                await asyncio.sleep(2)
    except Exception as e:
        await ctx.send(f"🧿 I could not load my tracks, seeker: {e}", delete_after=30)
    
    finally:
        guild_id = voice_channel.guild.id
        was_stopped = guild_id in stopped_early
        stopped_early.discard(guild_id)
        active_sessions.discard(guild_id)
        active_playlist_states.pop(guild_id, None)
        view.stop()
        if vc.is_connected():
            await vc.disconnect()
        await delete_msg_safe(view.msg)
        await delete_msg_safe(start_msg)
        if not was_stopped:
            end_msg = await ctx.send(end_text)
            await delete_msg_safe(end_msg, delay=end_delay)


@bot.command()
async def moon(ctx, *, channel_name: str = None):
    await delete_msg_safe(ctx.message)
    voice_channel = await resolve_voice_channel(ctx, channel_name)
    if not voice_channel:
        return

    track = random.choice(GUIDED_MEDITATION)
    start_msg = await ctx.send(
        f"I call your spirit unto *{voice_channel.name}* for __{track['theme']}__. I await your arrival seeker..."
    )
    try:
        vc = await connect_clean(voice_channel)
    except Exception as e:
        await ctx.send(f"🧿 I could not connect to the voice channel: {e}", delete_after=5)
        await delete_msg_safe(start_msg)
        return

    try:
        await play_track_with_guard(vc, track["url"])
    finally:
        if vc.is_connected():
            await vc.disconnect()
        await delete_msg_safe(start_msg)
        end_msg = await ctx.send(f"*{track['theme']}* is complete. Asé. 🌑")
        await delete_msg_safe(end_msg, delay=20)


@bot.command()
async def ase(ctx, *, channel_name: str = None):
    await run_playlist_command(
        ctx,
        channel_name,
        PLAYLIST,
        mode="Asé Resonance",
        loops=1,
        start_text="🌕 Asé seeker. Come meditate with me in *{channel}* and elevate Earth's resonance.",
        end_text="🌑 Our journey is complete. The Avaturtle will return...",
        end_delay=600,
    )


@bot.command()
async def sleep(ctx, *, channel_name: str = None):
    await run_playlist_command(
        ctx,
        channel_name,
        SLEEP_PLAYLIST,
        mode="8-Hour Sleep Field",
        loops=18,
        start_text="🌕 Asé seeker. I will begin our 8-hour session in *{channel}*. Join me...",
        end_text="🌗 Our deep night journey is complete. May you rest peacefully! The Avaturtle will return...",
        end_delay=600,
    )


@bot.command()
async def stop(ctx):
    await delete_msg_safe(ctx.message)
    async with ctx.channel.typing():
        await asyncio.sleep(1)
        if ctx.voice_client:
            if ctx.guild:
                stopped_early.add(ctx.guild.id)
            await ctx.voice_client.disconnect()
            msg = await ctx.send("🪬 Asé. Our journey ended early. The Avaturtle will return.")
        else:
            msg = await ctx.send("🧿 I could not find a voice channel, seeker.")
    await delete_msg_safe(msg, delay=20)


async def run_guided_session(track: dict, lead_minutes: int):
    text_channel = bot.get_channel(TEXT_CHANNEL_ID)
    voice_channel = bot.get_channel(VOICE_CHANNEL_ID)
    if not text_channel or not voice_channel:
        return

    rollcall_emojis = ["🌙", "🪷", "🪻", "🔮", "🌌", "🪬", "<:solunar:1578372289940947115>", "<:trappedthib:1573510206506406049>"]
    chosen_emoji = random.choice(rollcall_emojis)
    
    cryptic_text = await generate_cryptic_invite(track["duration"], track["theme"], lead_minutes, channel=text_channel)
    warning_msg = await text_channel.send(
        f"{cryptic_text}\n\n"
        f"*Choose {chosen_emoji} if you shall join me in __{voice_channel.name}__ or watch from afar..*"
    )
    try:
        await warning_msg.add_reaction(chosen_emoji)
        await asyncio.sleep(0.25)
    except Exception:
        pass

    await asyncio.sleep(lead_minutes * 60)
    await delete_msg_safe(warning_msg)
    
    guild_id = voice_channel.guild.id
    running_state = active_playlist_states.get(guild_id)
    existing_vc = voice_channel.guild.voice_client

    # Case 1: Only interrupt an active !sleep session
    if (
        running_state
        and running_state.get("mode") == "8-Hour Sleep Field"
        and existing_vc
        and existing_vc.is_connected()
    ):
        running_state["interrupt_track"] = track
        if existing_vc.is_playing() or existing_vc.is_paused():
            existing_vc.stop()
        return

    # Case 2: Another session (like !ase or !star) is active -> do not interrupt
    if existing_vc and existing_vc.is_connected():
        return

    # Case 3: Idle -> connect standalone, play the guided track, then disconnect
    try:
        vc = await connect_clean(voice_channel)
    except Exception as e:
        print(f"Guided session failed to connect: {e}")
        return

    try:
        await play_track_with_guard(vc, track["url"])
    finally:
        if vc.is_connected():
            await vc.disconnect()
        await delete_msg_safe(warning_msg)
        end_msg = await text_channel.send(
            f"Our session has dissolved back into the ether. The Avaturtle shall return. 🌑 Asé.."
        )
        await delete_msg_safe(end_msg, delay=15)


async def random_guided_scheduler():
    await bot.wait_until_ready()
    scheduled_day = None
    daily_times = []

    while not bot.is_closed():
        now_utc = datetime.now(timezone.utc)
        today_str = now_utc.strftime("%Y-%m-%d")
        if scheduled_day != today_str:
            scheduled_day = today_str
            count = random.randint(1, 3)
            chosen = []
            while len(chosen) < count:
                cand = random.randint(0, 23 * 60 + 59)
                if all(abs(cand - m) >= 120 for m in chosen):
                    chosen.append(cand)
            daily_times = sorted(f"{m // 60:02d}:{m % 60:02d}" for m in chosen)
            print(f"Today's random Thibby guided sessions (UTC): {daily_times}")

        hhmm = now_utc.strftime("%H:%M")
        if hhmm in daily_times:
            daily_times.remove(hhmm)
            bot.loop.create_task(run_guided_session(random.choice(GUIDED_MEDITATION), random.randint(5, 10)))

        await asyncio.sleep(30)


@bot.event
async def on_message(message):
    global last_ai_reply_time
    await bot.process_commands(message)
    if message.author == bot.user or message.content.startswith("!"):
        return
   
    is_from_tammy = message.author.id == TAMMY_ID

    if is_from_tammy:
      sender_note = (
          "You are replying directly to your older sister Tammy the Turtle. You are her little brother."
      )
    else:
      sender_note = (
          f"You are replying to {message.author.display_name} (a Haven member)."
      )
    
    replied_context = ""
    if message.reference and message.reference.message_id:
        try:
            ref_msg = message.reference.resolved or await message.channel.fetch_message(message.reference.message_id)
            if ref_msg:
                replied_context = f"Replying to {ref_msg.author.display_name}: {ref_msg.content[:200]}"
        except Exception:
            pass

    full_context = f"{sender_note}\n{replied_context}".strip()

    key = (message.channel.id, message.author.id)
    lower = message.content.lower()
    mentioned = bot.user in message.mentions
    if mentioned or any(w in lower for w in ("thibby", "thibodeaux", "meditation", "sleep", "meditate", "sleep")):
        try:
            await message.add_reaction(random.choice(["💜", "🌌", "🪻", "🪷", "🔮", "🎆", "<:trappedthib:1573510206506406049>", "<:bbythib:1567141373524844564>"]))
        except Exception as e:
            print(f"Failed to add reaction: {e}")

    now_ts = asyncio.get_running_loop().time()

    # Step 1: If this member has a recent pending offer (< 120s) and says yes, start it
    offer = pending_session_offers.get(key)
    if offer and (now_ts - offer["created_at"] <= 120):
        confirm_words = ("yes", "yeah", "yep", "yup", "sure", "please", "do it", "open it", "start it", "let's do it", "lets do it")
        if any(w == lower or lower.startswith(w + " ") or lower.startswith(w + ",") or f" {w}" in f" {lower}" for w in confirm_words):
            pending_session_offers.pop(key, None)
            fake_ctx = await bot.get_context(message)
            mode_kind = offer["kind"]
            target_vc = offer.get("channel_name")
            if mode_kind == "sleep":
                bot.loop.create_task(sleep(fake_ctx, channel_name=target_vc))
            elif mode_kind == "ase":
                bot.loop.create_task(ase(fake_ctx, channel_name=target_vc))
            else:
                bot.loop.create_task(moon(fake_ctx, channel_name=target_vc))
            return
    elif offer:
        pending_session_offers.pop(key, None)

    # Step 2: Detect if the member is asking for sleep, ambient, or guided meditation
    asks_sleep = any(p in lower for p in ("sleep session", "sleep meditation", "put me to sleep", "need sleep", "8 hour", "i want to sleep"))
    asks_ase = any(p in lower for p in ("ambient session", "ase session", "asé session", "audio meditations"))
    asks_meditation = any(p in lower for p in ("meditation", "meditate", "guided", "calm my mind", "need peace"))
    offered_kind = "sleep" if asks_sleep else ("ase" if asks_ase else ("moon" if asks_meditation else None))
    
    # Extract an optional voice channel name like "in stu" or "in voice chat"
    vc_match = re.search(r"\b(?:in|inside|into)\s+(?:the\s+)?([a-z0-9_-]{2,30})\b", lower)
    requested_vc = vc_match.group(1) if vc_match else None
    # Avoid treating common non-channel words after "in" as a channel name unless needed
    if requested_vc in ("voice", "vc", "chat", "here"):
        requested_vc = None
    
    # Step 3
    if offered_kind and (mentioned or "thibby" in lower):
        pending_session_offers[key] = {"kind": offered_kind, "channel_name": requested_vc, "created_at": now_ts}
        vc_hint = f" in '{requested_vc}'" if requested_vc else ""
        offer_label = {
            "sleep": f"the 8-hour sleep session{vc_hint}",
            "ase": f"an ambient resonance session{vc_hint}",
            "moon": f"a guided meditation{vc_hint}",
        }[offered_kind]
        full_context = (
            f"{full_context}\n"
            f"Ask {message.author.display_name} gently if they want you to open {offer_label} in voice right now."
        ).strip()
    
    triggers = ("thibby", "meditate", "meditation", "aśe", "chakra", "dream", "spiritual")
    if (mentioned or any(w in lower for w in triggers)) and (now_ts - last_ai_reply_time > 2):
        if is_from_tammy:
            tracker = sibling_chat_tracker.get(message.channel.id, {"count": 0, "ts": 0.0})
            if now_ts - tracker["ts"] > 120:
                tracker = {"count": 0, "ts": now_ts}
            if tracker["count"] >= 2:
                return
            tracker["count"] += 1
            tracker["ts"] = now_ts
            sibling_chat_tracker[message.channel.id] = tracker
        else:
            sibling_chat_tracker.pop(message.channel.id, None)

        last_ai_reply_time = now_ts
        reply = await generate_free_reply(message.content, channel=message.channel, context=full_context)
        if reply:
            await message.channel.send(reply)

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user.name}")
    bot.loop.create_task(random_guided_scheduler())


bot.run(TOKEN)
