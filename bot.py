import nextcord
from nextcord.ext import commands
import asyncio
import datetime
import os
import random
import aiohttp

# --- MOBILE SECURE CONFIGURATION ---
# We use os.environ to keep your token hidden safely in Railway settings!
TOKEN = os.environ.get('DISCORD_TOKEN')

# Replace these numbers with your actual Discord IDs (keep them as numbers, no quotes)
TEXT_CHANNEL_ID = 1562785873261764635
VOICE_CHANNEL_ID = 1562785873429274624 
ROLE_TO_PING_ID = 1563428437513740418  

# YouTube links
PLAYLIST = [
    "https://ia601806.us.archive.org/35/items/meditation-0_202610/MEDITATION 0.mp3",
    "https://ia601800.us.archive.org/12/items/meditation-2_202610/MEDITATION 1.mp3",
    "https://ia601800.us.archive.org/12/items/meditation-2_202610/MEDITATION 2.mp3",
    "https://ia601600.us.archive.org/14/items/meditation-7/Meditation 7.mp3",
    "https://ia601600.us.archive.org/14/items/meditation-7/Meditation 8.mp3",
    "https://ia601800.us.archive.org/12/items/meditation-2_202610/MEDITATION 3.mp3",
    "https://ia600407.us.archive.org/9/items/meditation-9/Meditation 9.mp3",
]

SLEEP_PLAYLIST = [ 
    "https://ia601806.us.archive.org/35/items/meditation-0_202610/MEDITATION 0.mp3",
    "https://ia601800.us.archive.org/12/items/meditation-2_202610/MEDITATION 1.mp3",
    "https://ia601800.us.archive.org/12/items/meditation-2_202610/MEDITATION 2.mp3",
    "https://ia601600.us.archive.org/14/items/meditation-7/Meditation 7.mp3",
    "https://ia601600.us.archive.org/14/items/meditation-7/Meditation 8.mp3",
    "https://ia601800.us.archive.org/12/items/meditation-2_202610/MEDITATION 3.mp3",
    "https://ia903108.us.archive.org/20/items/meditation-4/MEDITATION 4.mp3",
]

GUIDED_MEDITATION = [
    {
        "url": "https://ia601800.us.archive.org/12/items/meditation-2_202610/MEDITATION%202.mp3",
        "duration": "5 Minute",
        "theme": "Heart-Brain Cohesion",
    },
    {
        "url": "https://ia601800.us.archive.org/12/items/meditation-2_202610/MEDITATION%203.mp3",
        "duration": "5 Minute",
        "theme": "Global Healing Meditation",
    },
    {
        "url": "https://ia600700.us.archive.org/13/items/viking-meditation/3%20Minute%20Breathing%20Meditation.mp3",
        "duration": "3 Minute",
        "theme": "Breathing Meditation",
    },
    {
        "url": "https://dn721803.ca.archive.org/0/items/viking-meditation/5%20Minute%20Body%20Scan%20Meditation.mp3",
        "duration": "5 Minute",
        "theme": "Body Scan Meditation",
    },
    {
        "url": "https://dn721803.ca.archive.org/0/items/viking-meditation/An%20Honest%20Meditation.mp3",
        "duration": "2 Minute",
        "theme": "A Very Honest Meditation",
    },
    {
        "url": "https://dn721803.ca.archive.org/0/items/viking-meditation/Breathing%20Meditation.mp3",
        "duration": "5 Minute",
        "theme": "Breathing Meditation",
    },
    {
        "url": "https://dn721803.ca.archive.org/0/items/viking-meditation/Nesso.mp3",
        "duration": "7 Minute",
        "theme": "A Neopaganfolk & Viking Meditation",
    },
    {
        "url": "https://dn721803.ca.archive.org/0/items/viking-meditation/Overcome%20Imposter%20Syndrome%205%20Min%20Meditation.mp3",
        "duration": "5 Minute",
        "theme": "Overcome Imposter Syndrome Meditation",
    },
    {
        "url": "https://dn721803.ca.archive.org/0/items/viking-meditation/Yoga%20Meditation%20.mp3",
        "duration": "6 Minute",
        "theme": "Guided Yoga Meditation",
    },
    {
        "url": "https://dn721803.ca.archive.org/0/items/viking-meditation/SpongeBob%20Meditation%20.mp3",
        "duration": "2 Minute",
        "theme": "SpongeBob Meditation",
    },
]

GREENPT_API_KEY = os.getenv("GREENPT_API_KEY")

async def generate_free_reply(user_message: str) -> str | None:
    if not GREENPT_API_KEY:
        return None
async def generate_cryptic_invite(duration: str, theme: str, minutes_until: int) -> str:
    fallback = (
        f"🌌 The astral tide shifts in {minutes_until} minutes... "
        f"a **{duration}** frequency of *{theme}* awaits in the sanctuary."
    )

    # Pick whichever Green AI provider key you added to Railway
    if GREENPT_API_KEY:
        api_url = "https://api.greenpt.ai/v1/chat/completions"
        api_key = GREENPT_API_KEY
        model = "glm-5.3-flash"
    else:
        return fallback

    prompt = (
        f"You are Thibby the Galactic Avatar Turtle (Avaturtle) on Gaia's Haven. "
        f"Write a short, mysterious, poetic 2-sentence invitation summoning seekers to a voice meditation "
        f"starting in {minutes_until} minutes. You MUST clearly include the exact duration '{duration}' "
        f"and the exact theme '{theme}'. No hashtags, no brackets, no meta commentary."
    )

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 110,
        "temperature": 0.85,
    }

    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=8)) as session:
            async with session.post(api_url, headers=headers, json=payload) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    text = data["choices"][0]["message"]["content"].strip()
                    if text:
                        return text
    except Exception as e:
        print(f"Green AI fallback triggered: {e}")

    return fallback


# Track playlist position
current_track_index = 0

intents = nextcord.Intents.default()
intents.message_content = True
intents.voice_states = True
bot = commands.Bot(command_prefix="!", intents=intents)

FFMPEG_OPTIONS = {
    'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5 -nostdin',
    'options': '-vn'
}

async def run_guided_session(track: dict, lead_minutes: int):
    text_channel = bot.get_channel(TEXT_CHANNEL_ID)
    voice_channel = bot.get_channel(VOICE_CHANNEL_ID)
    if not text_channel or not voice_channel:
        return

    # Don't interrupt an active !ase or !sleep session
    if voice_channel.guild.voice_client and voice_channel.guild.voice_client.is_connected():
        print("I am already in a healing theta session. The Avaturtle will return.")
        return

    cryptic_text = await generate_cryptic_invite(track["duration"], track["theme"], lead_minutes)
    warning_msg = await text_channel.send(
        f"<@&1563428437513740418>\n{cryptic_text}\n\n"
        f"*React with 🌑 for rollcall if you're entering **{voice_channel.name}** or tuning in from afar.*"
    )
    try:
        await warning_msg.add_reaction("🌙")
    except Exception:
        pass

    # Wait 5-10 minutes before joining voice
    await asyncio.sleep(lead_minutes * 60)

    # Re-check that a manual !ase or !sleep didn't start during the countdown
    if voice_channel.guild.voice_client and voice_channel.guild.voice_client.is_connected():
        return

    try:
        vc = await voice_channel.connect()
    except Exception as e:
        print(f"Guided session failed to connect: {e}")
        return

    try:
        audio_source = nextcord.FFmpegPCMAudio(track["url"], **FFMPEG_OPTIONS)
        vc.play(audio_source)

        while vc.is_playing():
            await asyncio.sleep(1)
            if not vc.channel.members or len(vc.channel.members) <= 1:
                vc.pause()
                await asyncio.sleep(0.1)
                vc.resume()
    finally:
        if vc.is_connected():
            await vc.disconnect()
        try:
            await warning_msg.delete()
        except Exception:
            pass
        end_msg = await text_channel.send(
            f"🌑 The **{track['duration']}** passage (*{track['theme']}*) has dissolved back into the ether. Asé."
        )
        await asyncio.sleep(15)
        try:
            await end_msg.delete()
        except Exception:
            pass


async def random_guided_scheduler():
    await bot.wait_until_ready()
    scheduled_day = None
    daily_times = []

    while not bot.is_closed():
        now_utc = datetime.utcnow()
        today_str = now_utc.strftime("%Y-%m-%d")

        # Pick 1 to 3 random HH:MM times once per day (spaced at least 2 hours apart)
        if scheduled_day != today_str:
            scheduled_day = today_str
            count = random.randint(1, 3)
            chosen_minutes = []
            while len(chosen_minutes) < count:
                candidate = random.randint(0, 23 * 60 + 59)
                if all(abs(candidate - m) >= 120 for m in chosen_minutes):
                    chosen_minutes.append(candidate)
            daily_times = sorted(f"{m // 60:02d}:{m % 60:02d}" for m in chosen_minutes)
            print(f"Today's random Thibby guided sessions (UTC): {daily_times}")

        current_hhmm = now_utc.strftime("%H:%M")
        if current_hhmm in daily_times:
            daily_times.remove(current_hhmm)
            track = random.choice(GUIDED_MEDITATION)
            lead_minutes = random.randint(5, 10)
            bot.loop.create_task(run_guided_session(track, lead_minutes))

        await asyncio.sleep(30)
        
        
class MeditationControlView(nextcord.ui.View):
    def __init__(self, vc: nextcord.VoiceClient):
        super().__init__(timeout=None)
        self.vc = vc
        self.loop_current = False

    @nextcord.ui.button(label="Rewind", style=nextcord.ButtonStyle.secondary, emoji="⏮️")
    async def rewind_button(self, button: nextcord.ui.Button, interaction: nextcord.Interaction):
        if not self.vc or not self.vc.is_connected():
            await interaction.response.send_message("🧿 I am not in a voice channel right now.", ephemeral=True)
            return
        self.state["loop_track"] = False
        self.state["action"] = "rewind"
        if self.vc.is_playing() or self.vc.is_paused():
            self.vc.stop()
        await interaction.response.send_message("⏮️ Rewinding to the previous frequency...", ephemeral=True)

    @nextcord.ui.button(label="Skip", style=nextcord.ButtonStyle.secondary, emoji="⏭️")
    async def skip_button(self, button: nextcord.ui.Button, interaction: nextcord.Interaction):
        if self.vc and self.vc.is_connected() and (self.vc.is_playing() or self.vc.is_paused()):
            self.loop_current = False
            self.vc.stop()
            await interaction.response.send_message("⏭️ Skipping to the next frequency...", ephemeral=True, delete_after=5)
        else:
            await interaction.response.send_message("🧿 No active track to skip, seeker.", ephemeral=True, delete_after=5)

    @nextcord.ui.button(label="Loop Track", style=nextcord.ButtonStyle.blurple, emoji="🔁")
    async def loop_button(self, button: nextcord.ui.Button, interaction: nextcord.Interaction):
        self.loop_current = not self.loop_current
        state = "enabled" if self.loop_current else "disabled"
        await interaction.response.send_message(f"🔁 Track loop {state}.", ephemeral=True, delete_after=5)

    @nextcord.ui.button(label="Stop", style=nextcord.ButtonStyle.red, emoji="⏹️")
    async def stop_button(self, button: nextcord.ui.Button, interaction: nextcord.Interaction):
        if self.vc and self.vc.is_connected():
            self.loop_current = False
            await self.vc.disconnect()
            await interaction.response.send_message("🪬 Journey ended. The Avaturtle rests.", ephemeral=True, delete_after=5)
            self.stop()
        else:
            await interaction.response.send_message("🧿 I am not in a voice channel, seeker.", ephemeral=True, delete_after=5)
  
    @nextcord.ui.button(label="Vol -", style=nextcord.ButtonStyle.gray, emoji="🔉")
    async def vol_down_btn(self, button: nextcord.ui.Button, interaction: nextcord.Interaction):
        self.state["volume"] = max(0.2, round(self.state["volume"] - 0.2, 2))
        if self.vc and self.vc.source and isinstance(self.vc.source, nextcord.PCMVolumeTransformer):
            self.vc.source.volume = self.state["volume"]
        await self._refresh_embed()
        await interaction.response.send_message(f"🔉 Volume: {int(self.state['volume'] * 100)}%", ephemeral=True, delete_after=4)

    @nextcord.ui.button(label="Vol +", style=nextcord.ButtonStyle.gray, emoji="🔊")
    async def vol_up_btn(self, button: nextcord.ui.Button, interaction: nextcord.Interaction):
        self.state["volume"] = min(1.5, round(self.state["volume"] + 0.2, 2))
        if self.vc and self.vc.source and isinstance(self.vc.source, nextcord.PCMVolumeTransformer):
            self.vc.source.volume = self.state["volume"]
        await self._refresh_embed()
        await interaction.response.send_message(f"🔊 Volume: {int(self.state['volume'] * 100)}%", ephemeral=True, delete_after=4)
        
@bot.command()
async def star(ctx, *, channel_name: str = None):
    try:
        await ctx.message.delete()
    except Exception as e:
        print(f"Failed to delete user command message: {e}")

    voice_channel = None
    if channel_name:
        for vc in ctx.guild.voice_channels:
            if channel_name.lower() in vc.name.lower():
                voice_channel = vc
                break
        if not voice_channel:
            await ctx.send(f"🧿 I could not find a voice channel matching '{channel_name}', seeker.", delete_after=5)
            return
    else:
        voice_channel = bot.get_channel(VOICE_CHANNEL_ID)

    if not voice_channel:
        await ctx.send("🧿 I could not find the voice channel, seeker.", delete_after=5)
        return

    track = random.choice(GUIDED_MEDITATION)
    start_msg = await ctx.send(
        f"⭐ **{track['duration']}** — *{track['theme']}*.\n"
        f"Step into **{voice_channel.name}** if your spirit calls you..."
    )

    try:
        if bot.voice_clients:
            for client in bot.voice_clients:
                if client.guild == voice_channel.guild:
                    await client.disconnect(force=True)
        vc = await voice_channel.connect()
    except Exception as e:
        await ctx.send(f"🧿 I could not connect to the voice channel: {e}", delete_after=5)
        return

    try:
        audio_source = nextcord.FFmpegPCMAudio(track["url"], **FFMPEG_OPTIONS)
        vc.play(audio_source)

        while vc.is_playing() or vc.is_paused():
            await asyncio.sleep(1)
            if not vc.is_connected():
                return
            if vc.channel and (not vc.channel.members or len(vc.channel.members) <= 1):
                vc.pause()
                await asyncio.sleep(0.1)
                vc.resume()
    finally:
        if vc.is_connected():
            await vc.disconnect()
        try:
            await start_msg.delete()
        except Exception:
            pass
        end_msg = await ctx.send(f"🌟 *{track['theme']}* ({track['duration']}) is complete. Asé.")
        await asyncio.sleep(20)
        try:
            await end_msg.delete()
        except Exception:
            pass

@bot.command()
async def ase(ctx, *, channel_name: str = None):
    # 1. Delete the user's command message instantly for clean chat
    try:
        await ctx.message.delete()
    except Exception as e:
        print(f"Failed to delete user command message: {e}")

    # 2. Determine which voice channel to join
    voice_channel = None
    if channel_name:
        # If you typed a room name (e.g., "!ase planetary"), look for it in the server
        for vc in ctx.guild.voice_channels:
            if channel_name.lower() in vc.name.lower():
                voice_channel = vc
                break
        if not voice_channel:
            await ctx.send(f"🧿 I could not find a voice channel matching '{channel_name}', seeker.", delete_after=5)
            return
    else:
        # Otherwise, default to your hardcoded meditation channel
        voice_channel = bot.get_channel(VOICE_CHANNEL_ID)

    if not voice_channel: 
        await ctx.send("🧿 I could not find the voice channel, seeker.")
        return

    # 3. Send Thibby's start response and save it to a variable
    start_msg = await ctx.send(f"🌕 Asé seeker. Come meditate with me in **{voice_channel.name}** and elevate Earth's resonance.")

    # Clean connection join
    try:
        if bot.voice_clients:
            for client in bot.voice_clients:
                if client.guild == voice_channel.guild:
                    await client.disconnect(force=True)
        vc = await voice_channel.connect()
    except Exception as e: 
        await ctx.send(f"🧿 I could not connect to the voice channel: {e}")
        return

    # Stream back-to-back (1 Full Loop)
    try: 
        for track_index in range(len(PLAYLIST)):
            # If you type !stop early during testing, kill the loop instantly
            if not vc.is_connected():
                print("Asé. 🪬 Our session ended early. I will return.")
                return
                
            stream_url = PLAYLIST[track_index]
            audio_source = nextcord.FFmpegPCMAudio(stream_url, **FFMPEG_OPTIONS)
            vc.play(audio_source)
            
            while vc.is_playing(): 
                await asyncio.sleep(1)
            if not vc.channel.members or len(vc.channel.members) <= 1: # Only the bot is left
                vc.pause()
                await asyncio.sleep(0.1)
                vc.resume()
                
            # Small 2-second breathing pause between tracks
            await asyncio.sleep(2)
            
           while True:
                if not vc.is_connected():
                    print("Asé. 🪬 Our session ended early. I will return.")
                    return

                audio_source = nextcord.FFmpegPCMAudio(stream_url, **FFMPEG_OPTIONS)
                vc.play(audio_source)

                while vc.is_playing() or vc.is_paused():
                    await asyncio.sleep(1)
                    if not vc.is_connected():
                        return
                    if vc.channel and (not vc.channel.members or len(vc.channel.members) <= 1):
                        vc.pause()
                        await asyncio.sleep(0.1)
                        vc.resume()

           if not control_view.loop_current:
               break
            
    except Exception as e: 
        await ctx.send(f"⛔️ Audio streaming error occurred during session: {e}")

    # Leave voice channel cleanly when the full loop finishes
    try:
        await vc.disconnect()
        
        # Delete Thibby's initial start announcement
        if start_msg:
            try:
                await start_msg.delete()
            except Exception as e:
                print(f"Failed to delete start message: {e}")

        # Send and auto-wipe the closing statement after 10 minutes
        end_msg = await ctx.send("🌑 Our journey is complete. May peace be upon your path! Asé.")
        await asyncio.sleep(600)
        try:
            await end_msg.delete()
        except Exception as e:
            print(f"Failed to delete closing message: {e}")
            
    except:
        pass
    
    control_view = MeditationControlView(vc)
    control_embed = nextcord.Embed(
        title="🌌 Thibby's Harmonic Controls",
        description=f"Streaming in **{voice_channel.name}**",
        color=nextcord.Color.blurple()
    )
    panel_msg = await ctx.send(embed=control_embed, view=control_view)
    
@bot.command()
async def stop(ctx):
    try: 
        await ctx.message.delete()
    except:
        pass
    
    async with ctx.channel.typing():
        await asyncio.sleep(1)
        if ctx.voice_client:
           await ctx.voice_client.disconnect()
           msg = await ctx.send("🪬 Asé. Our journey ended early. The Avaturtle will return.")
        else:
           msg = await ctx.send("🧿 I could not find a voice channel, seeker.")
    
    await asyncio.sleep(20)

@bot.command()
# 1. 
async def sleep(ctx, *, channel_name: str = None):
    # 2. DELETE USER COMMAND MESSAGE INSTANTLY
    try:
        await ctx.message.delete()
    except Exception as e:
        print(f"Failed to delete user message: {e}")

    # 3. CHOOSE CHANNEL: Custom room if typed, otherwise default 
    voice_channel = None
    if channel_name:
        for vc in ctx.guild.voice_channels:
            if channel_name.lower() in vc.name.lower():
                voice_channel = vc
                break
        if not voice_channel:
            await ctx.send(f"🧿 I could not find a voice channel matching '{channel_name}', seeker.", delete_after=5)
            return
    else:
        voice_channel = bot.get_channel(VOICE_CHANNEL_ID)

    if not voice_channel: 
        await ctx.send("🧿 I could not find a voice channel, seeker.")
        return

    async with ctx.channel.typing():
        await asyncio.sleep(1)
        # 4. Save start message reference into "start_msg" so we can delete it later
        start_msg = await ctx.send(f"🧞 Asé seeker. We will begin our 8-hour continuous harmonic resonance field in **{voice_channel.name}**. Join me...")

    try:
        if bot.voice_clients:
            for client in bot.voice_clients:
                if client.guild == voice_channel.guild:
                    await client.disconnect(force=True)
        vc = await voice_channel.connect()
    except Exception as e: 
        await ctx.send(f"❌ Failed to join voice: {e}")
        return

    # Stream the playlist continuously for ~15 full cycles (~8 hours)
    try: 
        for loop_count in range(32):
            print(f"Starting 8-hour playlist cycle {loop_count + 1} of 32...")
            
            for track_index in range(len(SLEEP_PLAYLIST)):
                if not vc.is_connected():
                    print("Asé. 🪬 Our sleep journey ended early.")
                    return
                    
                stream_url = SLEEP_PLAYLIST[track_index]
                audio_source = nextcord.FFmpegPCMAudio(stream_url, **FFMPEG_OPTIONS)
                vc.play(audio_source)
                
                while vc.is_playing(): 
                    await asyncio.sleep(1)
                if not vc.channel.members or len(vc.channel.members) <= 1: # Only the bot is left
                    vc.pause()
                    await asyncio.sleep(0.1)
                    vc.resume()
                    
                await asyncio.sleep(2)
            
    except Exception as e: 
        await ctx.send(f"My Avaturtle duties await. Until next time, seeker.: {e}")

    # 5. CLEAN UP MESSAGES WHEN FINISHED
    try:
        await vc.disconnect()
        
        # Delete the start announcement
        if start_msg:
            try:
                await start_msg.delete()
            except Exception as e:
                print(f"Failed to delete start message: {e}")

        # Send closing message
        end_msg = await ctx.send("🌗 Our deep night journey is complete. May you rest peacefully! Asé.")
        
            
    control_view = MeditationControlView(vc)
    control_embed = nextcord.Embed(
        title="🌌 Thibby's Harmonic Controls",
        description=f"Streaming in **{voice_channel.name}**",
        color=nextcord.Color.blurple()
    )
    panel_msg = await ctx.send(embed=control_embed, view=control_view)
    
    except:
        pass


@bot.event
async def on_message(message):
    # Always let the bot process commands properly first
    await bot.process_commands(message)

    # Ignore messages sent by the bot itself
    if message.author == bot.user:
        return

        # Check if the user's ID is mentioned in the message text
    if bot.user in message.mentions or "thibby" in message.content.lower():
        try:
            reactions = ["💜", "🌌", "🪻", "🪷", "🔮",]
            
            chosen_emoji = random.choice(reactions)
           
            await message.add_reaction(chosen_emoji)
            
    global last_ai_reply_time
    now_ts = asyncio.get_running_loop().time()
    triggers = ("thibby", "meditate", "meditation", "sleep", "ase", "peace", "breath")

    if (bot.user in message.mentions or any(w in message.content.lower() for w in triggers)) and (now_ts - last_ai_reply_time > 120):
        reply = await generate_free_reply(message.content)
        if reply:
            last_ai_reply_time = now_ts
            ai_msg = await message.channel.send(reply)
            await asyncio.sleep(30)
            try:
                await ai_msg.delete()
        except Exception:
            pass
            
        except Exception as e:
            print(f"Failed to add reaction: {e}")


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user.name}")
    bot.loop.create_task(meditation_scheduler())

bot.run(TOKEN)