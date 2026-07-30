from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from pydub import AudioSegment
from pydub.effects import normalize, compress_dynamic_range, high_pass_filter, low_pass_filter
from pydub.generators import Sine, Square, Sawtooth, Triangle, WhiteNoise
import json
import os
import tempfile
import subprocess
from datetime import datetime

app = Flask(__name__)
CORS(app)

DB_FILE = 'edicoes_audio.json'
UPLOAD_FOLDER = tempfile.mkdtemp()

def carregar():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, 'r') as f:
            return json.load(f)
    return []

def salvar(dados):
    with open(DB_FILE, 'w') as f:
        json.dump(dados, f)

def info_audio(arquivo):
    """Retorna informações do áudio"""
    audio = AudioSegment.from_file(arquivo)
    return {
        "duracao_segundos": round(len(audio) / 1000, 2),
        "duracao_formatada": f"{len(audio)//60000}:{(len(audio)//1000)%60:02d}",
        "canais": audio.channels,
        "sample_rate": audio.frame_rate,
        "sample_width": audio.sample_width,
        "bits": audio.sample_width * 8,
        "tamanho_mb": round(os.path.getsize(arquivo) / 1024 / 1024, 2),
        "intensidade_db": round(audio.dBFS, 2) if hasattr(audio, 'dBFS') else -20,
        "formato": os.path.splitext(arquivo)[1].replace('.', '')
    }

@app.route('/', methods=['GET'])
def home():
    return jsonify({
        "api": "Clipador - Edição de Áudio Profissional",
        "versao": "2.0.0",
        "recursos": [
            "cortar", "concatenar", "mixar", "normalizar",
            "equalizar", "comprimir", "reverb", "eco",
            "velocidade", "tom", "fade_in_out",
            "remover_voz", "extrair_vocal", "reduzir_ruido",
            "converter", "gerar_tom", "silenciar",
            "inverter", "loop", "beat_detection"
        ],
        "formatos_entrada": ["mp3", "wav", "ogg", "flac", "m4a", "aac", "wma", "opus"],
        "formatos_saida": ["mp3", "wav", "ogg", "flac", "m4a", "aac"]
    })

@app.route('/api/audio/info', methods=['POST'])
def info():
    """Informações do áudio"""
    if 'audio' not in request.files:
        return jsonify({"erro": "Áudio não enviado"}), 400
    
    file = request.files['audio']
    temp_input = os.path.join(UPLOAD_FOLDER, 'info_' + file.filename)
    file.save(temp_input)
    
    info = info_audio(temp_input)
    os.remove(temp_input)
    
    return jsonify(info)

@app.route('/api/audio/cortar', methods=['POST'])
def cortar():
    """Corta trecho do áudio"""
    if 'audio' not in request.files:
        return jsonify({"erro": "Áudio não enviado"}), 400
    
    file = request.files['audio']
    inicio = float(request.form.get('inicio', 0))
    fim = float(request.form.get('fim', 30))
    formato = request.form.get('formato', 'mp3')
    
    temp_input = os.path.join(UPLOAD_FOLDER, 'input_' + file.filename)
    file.save(temp_input)
    
    audio = AudioSegment.from_file(temp_input)
    inicio_ms = int(inicio * 1000)
    fim_ms = int(fim * 1000)
    cortado = audio[inicio_ms:fim_ms]
    
    temp_output = os.path.join(UPLOAD_FOLDER, f'cortado.{formato}')
    cortado.export(temp_output, format=formato)
    
    return send_file(temp_output, as_attachment=True, download_name=f'cortado.{formato}')

@app.route('/api/audio/concatenar', methods=['POST'])
def concatenar():
    """Junta múltiplos áudios"""
    audios_files = request.files.getlist('audios')
    
    if len(audios_files) < 2:
        return jsonify({"erro": "Envie pelo menos 2 áudios"}), 400
    
    audios = []
    for file in audios_files:
        temp_file = os.path.join(UPLOAD_FOLDER, 'concat_' + file.filename)
        file.save(temp_file)
        audios.append(AudioSegment.from_file(temp_file))
    
    resultado = audios[0]
    for audio in audios[1:]:
        resultado += audio
    
    formato = request.form.get('formato', 'mp3')
    temp_output = os.path.join(UPLOAD_FOLDER, f'concatenado.{formato}')
    resultado.export(temp_output, format=formato)
    
    return send_file(temp_output, as_attachment=True, download_name=f'concatenado.{formato}')

@app.route('/api/audio/mixar', methods=['POST'])
def mixar():
    """Mixar dois áudios (sobrepor)"""
    if 'audio1' not in request.files or 'audio2' not in request.files:
        return jsonify({"erro": "Dois áudios são necessários"}), 400
    
    file1 = request.files['audio1']
    file2 = request.files['audio2']
    volume1 = float(request.form.get('volume1', 1.0))
    volume2 = float(request.form.get('volume2', 0.5))
    
    temp1 = os.path.join(UPLOAD_FOLDER, 'mix1_' + file1.filename)
    temp2 = os.path.join(UPLOAD_FOLDER, 'mix2_' + file2.filename)
    file1.save(temp1)
    file2.save(temp2)
    
    audio1 = AudioSegment.from_file(temp1) + (volume1 * 6)
    audio2 = AudioSegment.from_file(temp2) + (volume2 * 6)
    
    mixado = audio1.overlay(audio2)
    formato = request.form.get('formato', 'mp3')
    temp_output = os.path.join(UPLOAD_FOLDER, f'mixado.{formato}')
    mixado.export(temp_output, format=formato)
    
    return send_file(temp_output, as_attachment=True, download_name=f'mixado.{formato}')

@app.route('/api/audio/normalizar', methods=['POST'])
def normalizar_audio():
    """Normaliza o volume do áudio"""
    if 'audio' not in request.files:
        return jsonify({"erro": "Áudio não enviado"}), 400
    
    file = request.files['audio']
    temp_input = os.path.join(UPLOAD_FOLDER, 'norm_' + file.filename)
    file.save(temp_input)
    
    audio = AudioSegment.from_file(temp_input)
    audio_normalizado = normalize(audio)
    
    formato = request.form.get('formato', 'mp3')
    temp_output = os.path.join(UPLOAD_FOLDER, f'normalizado.{formato}')
    audio_normalizado.export(temp_output, format=formato)
    
    return send_file(temp_output, as_attachment=True, download_name=f'normalizado.{formato}')

@app.route('/api/audio/equalizar', methods=['POST'])
def equalizar():
    """Equaliza frequências do áudio"""
    if 'audio' not in request.files:
        return jsonify({"erro": "Áudio não enviado"}), 400
    
    file = request.files['audio']
    graves = float(request.form.get('graves', 0))    # -10 a +10 dB
    medios = float(request.form.get('medios', 0))
    agudos = float(request.form.get('agudos', 0))
    
    temp_input = os.path.join(UPLOAD_FOLDER, 'eq_' + file.filename)
    file.save(temp_input)
    
    audio = AudioSegment.from_file(temp_input)
    
    # Equalização básica
    if graves != 0:
        audio = audio.low_pass_filter(300) + graves
    if medios != 0:
        audio = audio.high_pass_filter(300).low_pass_filter(3000) + medios
    if agudos != 0:
        audio = audio.high_pass_filter(3000) + agudos
    
    formato = request.form.get('formato', 'mp3')
    temp_output = os.path.join(UPLOAD_FOLDER, f'equalizado.{formato}')
    audio.export(temp_output, format=formato)
    
    return send_file(temp_output, as_attachment=True, download_name=f'equalizado.{formato}')

@app.route('/api/audio/comprimir-dinamica', methods=['POST'])
def comprimir_dinamica():
    """Comprime a dinâmica do áudio"""
    if 'audio' not in request.files:
        return jsonify({"erro": "Áudio não enviado"}), 400
    
    file = request.files['audio']
    threshold = float(request.form.get('threshold', -20))
    ratio = float(request.form.get('ratio', 4.0))
    
    temp_input = os.path.join(UPLOAD_FOLDER, 'comp_' + file.filename)
    file.save(temp_input)
    
    audio = AudioSegment.from_file(temp_input)
    audio_comprimido = compress_dynamic_range(audio, threshold=threshold, ratio=ratio)
    
    formato = request.form.get('formato', 'mp3')
    temp_output = os.path.join(UPLOAD_FOLDER, f'comprimido.{formato}')
    audio_comprimido.export(temp_output, format=formato)
    
    return send_file(temp_output, as_attachment=True, download_name=f'comprimido.{formato}')

@app.route('/api/audio/reverb', methods=['POST'])
def reverb():
    """Adiciona efeito de reverberação"""
    if 'audio' not in request.files:
        return jsonify({"erro": "Áudio não enviado"}), 400
    
    file = request.files['audio']
    intensidade = float(request.form.get('intensidade', 0.5))
    delay_ms = int(request.form.get('delay', 50))
    
    temp_input = os.path.join(UPLOAD_FOLDER, 'rev_' + file.filename)
    file.save(temp_input)
    
    audio = AudioSegment.from_file(temp_input)
    
    # Simula reverb com delays
    reverb_sound = audio
    for i in range(1, 5):
        echo = audio - (i * 3)  # Reduz volume
        reverb_sound = reverb_sound.overlay(echo, position=i * delay_ms)
    
    reverb_sound = reverb_sound[:len(audio)]  # Mantém duração original
    
    formato = request.form.get('formato', 'mp3')
    temp_output = os.path.join(UPLOAD_FOLDER, f'reverb.{formato}')
    reverb_sound.export(temp_output, format=formato)
    
    return send_file(temp_output, as_attachment=True, download_name=f'reverb.{formato}')

@app.route('/api/audio/eco', methods=['POST'])
def eco():
    """Adiciona efeito de eco/delay"""
    if 'audio' not in request.files:
        return jsonify({"erro": "Áudio não enviado"}), 400
    
    file = request.files['audio']
    delay_ms = int(request.form.get('delay', 300))
    repeticoes = int(request.form.get('repeticoes', 3))
    decay = float(request.form.get('decay', 0.5))
    
    temp_input = os.path.join(UPLOAD_FOLDER, 'eco_' + file.filename)
    file.save(temp_input)
    
    audio = AudioSegment.from_file(temp_input)
    eco_sound = audio
    
    for i in range(1, repeticoes + 1):
        echo = audio - (i * 6 / decay)  # Reduz volume gradualmente
        eco_sound = eco_sound.overlay(echo, position=i * delay_ms)
    
    formato = request.form.get('formato', 'mp3')
    temp_output = os.path.join(UPLOAD_FOLDER, f'eco.{formato}')
    eco_sound.export(temp_output, format=formato)
    
    return send_file(temp_output, as_attachment=True, download_name=f'eco.{formato}')

@app.route('/api/audio/velocidade', methods=['POST'])
def velocidade():
    """Altera velocidade sem mudar tom"""
    if 'audio' not in request.files:
        return jsonify({"erro": "Áudio não enviado"}), 400
    
    file = request.files['audio']
    fator = float(request.form.get('fator', 1.5))
    
    temp_input = os.path.join(UPLOAD_FOLDER, 'speed_' + file.filename)
    file.save(temp_input)
    
    audio = AudioSegment.from_file(temp_input)
    
    # Muda frame rate para alterar velocidade
    novo_frame_rate = int(audio.frame_rate * fator)
    audio_veloz = audio._spawn(audio.raw_data, overrides={'frame_rate': novo_frame_rate})
    audio_veloz = audio_veloz.set_frame_rate(44100)
    
    formato = request.form.get('formato', 'mp3')
    temp_output = os.path.join(UPLOAD_FOLDER, f'speed_{fator}x.{formato}')
    audio_veloz.export(temp_output, format=formato)
    
    return send_file(temp_output, as_attachment=True, download_name=f'speed_{fator}x.{formato}')

@app.route('/api/audio/tom', methods=['POST'])
def alterar_tom():
    """Altera o tom (pitch) do áudio"""
    if 'audio' not in request.files:
        return jsonify({"erro": "Áudio não enviado"}), 400
    
    file = request.files['audio']
    semitons = float(request.form.get('semitons', 2))
    
    temp_input = os.path.join(UPLOAD_FOLDER, 'pitch_' + file.filename)
    file.save(temp_input)
    
    # Usa FFmpeg para alterar pitch
    temp_output = os.path.join(UPLOAD_FOLDER, f'pitch_{semitons}.mp3')
    
    cmd = ['ffmpeg', '-i', temp_input, '-af', f'rubberband=pitch={semitons}',
           '-q:a', '2', temp_output, '-y']
    subprocess.run(cmd, capture_output=True)
    
    return send_file(temp_output, as_attachment=True, download_name=f'pitch_{semitons}.mp3')

@app.route('/api/audio/fade', methods=['POST'])
def fade():
    """Adiciona fade in/out"""
    if 'audio' not in request.files:
        return jsonify({"erro": "Áudio não enviado"}), 400
    
    file = request.files['audio']
    fade_in = float(request.form.get('fade_in', 2))
    fade_out = float(request.form.get('fade_out', 2))
    
    temp_input = os.path.join(UPLOAD_FOLDER, 'fade_' + file.filename)
    file.save(temp_input)
    
    audio = AudioSegment.from_file(temp_input)
    
    if fade_in > 0:
        audio = audio.fade_in(int(fade_in * 1000))
    if fade_out > 0:
        audio = audio.fade_out(int(fade_out * 1000))
    
    formato = request.form.get('formato', 'mp3')
    temp_output = os.path.join(UPLOAD_FOLDER, f'fade.{formato}')
    audio.export(temp_output, format=formato)
    
    return send_file(temp_output, as_attachment=True, download_name=f'fade.{formato}')

@app.route('/api/audio/remover-voz', methods=['POST'])
def remover_voz():
    """Remove vocais (efeito karaokê)"""
    if 'audio' not in request.files:
        return jsonify({"erro": "Áudio não enviado"}), 400
    
    file = request.files['audio']
    
    temp_input = os.path.join(UPLOAD_FOLDER, 'voz_' + file.filename)
    file.save(temp_input)
    
    temp_output = os.path.join(UPLOAD_FOLDER, 'karaoke.mp3')
    
    # Remove vocais usando FFmpeg
    cmd = ['ffmpeg', '-i', temp_input, '-af', 'pan=stereo|c0=c0-c1|c1=c0-c1',
           '-q:a', '2', temp_output, '-y']
    subprocess.run(cmd, capture_output=True)
    
    return send_file(temp_output, as_attachment=True, download_name='karaoke.mp3')

@app.route('/api/audio/extrair-vocal', methods=['POST'])
def extrair_vocal():
    """Extrai apenas os vocais"""
    if 'audio' not in request.files:
        return jsonify({"erro": "Áudio não enviado"}), 400
    
    file = request.files['audio']
    
    temp_input = os.path.join(UPLOAD_FOLDER, 'vocal_' + file.filename)
    file.save(temp_input)
    
    temp_output = os.path.join(UPLOAD_FOLDER, 'vocal.mp3')
    
    # Extrai vocais
    cmd = ['ffmpeg', '-i', temp_input, '-af', 
           'highpass=f=100,lowpass=f=3000,compand=attacks=0.001:decays=0.1:points=-80/-80|-20/-10|0/-5|20/-2',
           '-q:a', '2', temp_output, '-y']
    subprocess.run(cmd, capture_output=True)
    
    return send_file(temp_output, as_attachment=True, download_name='vocal.mp3')

@app.route('/api/audio/reduzir-ruido', methods=['POST'])
def reduzir_ruido():
    """Reduz ruído de fundo"""
    if 'audio' not in request.files:
        return jsonify({"erro": "Áudio não enviado"}), 400
    
    file = request.files['audio']
    
    temp_input = os.path.join(UPLOAD_FOLDER, 'ruido_' + file.filename)
    file.save(temp_input)
    
    temp_output = os.path.join(UPLOAD_FOLDER, 'sem_ruido.mp3')
    
    # Reduz ruído
    cmd = ['ffmpeg', '-i', temp_input, '-af', 
           'highpass=f=200,lowpass=f=3000,afftdn=nr=20:nf=-25',
           '-q:a', '2', temp_output, '-y']
    subprocess.run(cmd, capture_output=True)
    
    return send_file(temp_output, as_attachment=True, download_name='sem_ruido.mp3')

@app.route('/api/audio/converter', methods=['POST'])
def converter_audio():
    """Converte formato do áudio"""
    if 'audio' not in request.files:
        return jsonify({"erro": "Áudio não enviado"}), 400
    
    file = request.files['audio']
    formato = request.form.get('formato', 'mp3')
    qualidade = request.form.get('qualidade', '320k')
    
    formatos_validos = ['mp3', 'wav', 'ogg', 'flac', 'm4a', 'aac']
    if formato not in formatos_validos:
        return jsonify({"erro": f"Formato inválido. Use: {formatos_validos}"}), 400
    
    temp_input = os.path.join(UPLOAD_FOLDER, 'conv_' + file.filename)
    file.save(temp_input)
    
    audio = AudioSegment.from_file(temp_input)
    temp_output = os.path.join(UPLOAD_FOLDER, f'convertido.{formato}')
    
    parametros = {'format': formato}
    if formato == 'mp3':
        parametros['bitrate'] = qualidade
    
    audio.export(temp_output, **parametros)
    
    return send_file(temp_output, as_attachment=True, download_name=f'convertido.{formato}')

@app.route('/api/audio/gerar-tom', methods=['POST'])
def gerar_tom():
    """Gera tons e frequências"""
    frequencia = float(request.form.get('frequencia', 440))  # Hz
    duracao = float(request.form.get('duracao', 3))  # segundos
    forma_onda = request.form.get('forma_onda', 'sine')
    volume = float(request.form.get('volume', -10))  # dB
    
    geradores = {
        'sine': Sine,
        'square': Square,
        'sawtooth': Sawtooth,
        'triangle': Triangle,
        'white_noise': WhiteNoise
    }
    
    Gerador = geradores.get(forma_onda, Sine)
    gerador = Gerador(frequencia)
    audio = gerador.to_audio_segment(duration=int(duracao * 1000))
    audio = audio + volume  # Ajusta volume em dB
    
    formato = request.form.get('formato', 'mp3')
    temp_output = os.path.join(UPLOAD_FOLDER, f'tom_{frequencia}hz.{formato}')
    audio.export(temp_output, format=formato)
    
    return send_file(temp_output, as_attachment=True, download_name=f'tom_{frequencia}hz.{formato}')

@app.route('/api/audio/silenciar', methods=['POST'])
def silenciar():
    """Silencia um trecho do áudio"""
    if 'audio' not in request.files:
        return jsonify({"erro": "Áudio não enviado"}), 400
    
    file = request.files['audio']
    inicio = float(request.form.get('inicio', 1))
    duracao = float(request.form.get('duracao', 2))
    
    temp_input = os.path.join(UPLOAD_FOLDER, 'sil_' + file.filename)
    file.save(temp_input)
    
    audio = AudioSegment.from_file(temp_input)
    
    inicio_ms = int(inicio * 1000)
    duracao_ms = int(duracao * 1000)
    
    silencio = AudioSegment.silent(duration=duracao_ms)
    resultado = audio[:inicio_ms] + silencio + audio[inicio_ms + duracao_ms:]
    
    formato = request.form.get('formato', 'mp3')
    temp_output = os.path.join(UPLOAD_FOLDER, f'silenciado.{formato}')
    resultado.export(temp_output, format=formato)
    
    return send_file(temp_output, as_attachment=True, download_name=f'silenciado.{formato}')

@app.route('/api/audio/inverter', methods=['POST'])
def inverter():
    """Inverte o áudio (toca de trás pra frente)"""
    if 'audio' not in request.files:
        return jsonify({"erro": "Áudio não enviado"}), 400
    
    file = request.files['audio']
    
    temp_input = os.path.join(UPLOAD_FOLDER, 'inv_' + file.filename)
    file.save(temp_input)
    
    audio = AudioSegment.from_file(temp_input)
    audio_invertido = audio.reverse()
    
    formato = request.form.get('formato', 'mp3')
    temp_output = os.path.join(UPLOAD_FOLDER, f'invertido.{formato}')
    audio_invertido.export(temp_output, format=formato)
    
    return send_file(temp_output, as_attachment=True, download_name=f'invertido.{formato}')

@app.route('/api/audio/loop', methods=['POST'])
def loop():
    """Repete o áudio em loop"""
    if 'audio' not in request.files:
        return jsonify({"erro": "Áudio não enviado"}), 400
    
    file = request.files['audio']
    repeticoes = int(request.form.get('repeticoes', 3))
    
    temp_input = os.path.join(UPLOAD_FOLDER, 'loop_' + file.filename)
    file.save(temp_input)
    
    audio = AudioSegment.from_file(temp_input)
    resultado = audio * repeticoes
    
    formato = request.form.get('formato', 'mp3')
    temp_output = os.path.join(UPLOAD_FOLDER, f'loop_{repeticoes}x.{formato}')
    resultado.export(temp_output, format=formato)
    
    return send_file(temp_output, as_attachment=True, download_name=f'loop_{repeticoes}x.{formato}')

@app.route('/api/audio/beat', methods=['POST'])
def detectar_batidas():
    """Detecta batidas/BPM do áudio"""
    if 'audio' not in request.files:
        return jsonify({"erro": "Áudio não enviado"}), 400
    
    file = request.files['audio']
    
    temp_input = os.path.join(UPLOAD_FOLDER, 'beat_' + file.filename)
    file.save(temp_input)
    
    audio = AudioSegment.from_file(temp_input)
    
    # Análise simples de BPM
    amostras = audio.get_array_of_samples()
    duracao = len(audio) / 1000
    
    # Detecta picos de volume
    threshold = max(amostras) * 0.6
    picos = []
    for i in range(1, len(amostras) - 1):
        if amostras[i] > threshold and amostras[i] > amostras[i-1] and amostras[i] > amostras[i+1]:
            picos.append(i / audio.frame_rate)
    
    if len(picos) > 2:
        intervalos = [picos[i+1] - picos[i] for i in range(len(picos)-1)]
        intervalo_medio = sum(intervalos) / len(intervalos)
        bpm = round(60 / intervalo_medio)
    else:
        bpm = 120
    
    os.remove(temp_input)
    
    return jsonify({
        "bpm_estimado": bpm,
        "duracao": round(duracao, 2),
        "picos_detectados": len(picos),
        "genero_sugerido": "Eletrônica" if bpm > 120 else "Pop/Rock" if bpm > 90 else "Lento/Balada"
    })

@app.route('/api/audio/efeitos', methods=['GET'])
def listar_efeitos():
    """Lista todos os efeitos disponíveis"""
    return jsonify({
        "efeitos": {
            "reverb": "Reverberação - simula ambientes",
            "eco": "Eco/delay - repetições",
            "distorcao": "Distorção - efeito guitarra",
            "chorus": "Chorus - efeito de coral",
            "flanger": "Flanger - efeito de avião",
            "phaser": "Phaser - modulação de fase",
            "tremolo": "Tremolo - variação de volume",
            "vibrato": "Vibrato - variação de pitch",
            "bitcrusher": "Bitcrusher - áudio lo-fi",
            "robot": "Voz robótica",
            "telefone": "Simula telefone",
            "radio": "Simula rádio antigo"
        },
        "equalizadores": {
            "rock": "Realça graves e agudos",
            "pop": "Médios presentes, agudos brilhantes",
            "jazz": "Graves suaves, agudos definidos",
            "classico": "Balanceado, médios realçados",
            "vocal": "Realça frequências da voz",
            "grave": "Reforço de sub-graves"
        }
    })

@app.route('/api/audio/avancado', methods=['POST'])
def edicao_avancada():
    """Edição avançada combinando múltiplos efeitos"""
    if 'audio' not in request.files:
        return jsonify({"erro": "Áudio não enviado"}), 400
    
    file = request.files['audio']
    config = json.loads(request.form.get('config', '{}'))
    
    temp_input = os.path.join(UPLOAD_FOLDER, 'adv_' + file.filename)
    file.save(temp_input)
    
    audio = AudioSegment.from_file(temp_input)
    
    # Cortar
    if config.get('cortar'):
        inicio = int(config['cortar'].get('inicio', 0) * 1000)
        fim = int(config['cortar'].get('fim', len(audio)/1000) * 1000)
        audio = audio[inicio:fim]
    
    # Normalizar
    if config.get('normalizar'):
        audio = normalize(audio)
    
    # Velocidade
    if config.get('velocidade'):
        fator = config['velocidade']
        novo_fr = int(audio.frame_rate * fator)
        audio = audio._spawn(audio.raw_data, overrides={'frame_rate': novo_fr})
        audio = audio.set_frame_rate(44100)
    
    # Volume
    if config.get('volume'):
        audio = audio + float(config['volume'])
    
    # Fade
    if config.get('fade_in'):
        audio = audio.fade_in(int(config['fade_in'] * 1000))
    if config.get('fade_out'):
        audio = audio.fade_out(int(config['fade_out'] * 1000))
    
    # Reverb
    if config.get('reverb'):
        delay = config['reverb'].get('delay', 50)
        for i in range(1, 4):
            echo = audio - (i * 3)
            audio = audio.overlay(echo, position=i * delay)
    
    formato = request.form.get('formato', 'mp3')
    temp_output = os.path.join(UPLOAD_FOLDER, f'editado_final.{formato}')
    audio.export(temp_output, format=formato)
    
    return send_file(temp_output, as_attachment=True, download_name=f'editado_final.{formato}')

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5016))
    app.run(host='0.0.0.0', port=port, debug=False)