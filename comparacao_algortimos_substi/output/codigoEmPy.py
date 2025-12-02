import collections
import os

# --- Configurações da Simulação ---

# Caminho para o arquivo de trace. SUBSTITUA pelo caminho do seu arquivo Moodle.
TRACE_FILE_PATH = 'entradas_de_enderecos.txt'

# Tamanho da página em bytes (4KB)
PAGE_SIZE = 4096

# Tamanhos de frames (quadros de página) a serem avaliados
# Você pode adicionar ou remover tamanhos conforme a sua necessidade de análise.
FRAME_SIZES = [4, 8, 16, 32, 64, 128]

# --- Configurações do Algoritmo LRU Aproximado (Aging) ---

# Número de bits do registrador de envelhecimento (R-bit + N bits para histórico)
BITS_FOR_AGING = 8 

# Intervalo de tempo (em referências/instruções) para o deslocamento/envelhecimento
# A cada AGING_INTERVAL referências, os registradores são deslocados para a direita.
AGING_INTERVAL = 10000 

# --------------------------------------------------------

def address_to_page_number(hex_address):
    """Converte um endereço hexadecimal de 32 bits para o número da página."""
    try:
        # O trace está no formato "31348900 W". Pegamos apenas o endereço.
        address = int(hex_address.split()[0], 16)
        # Número da página é o endereço dividido pelo tamanho da página
        return address // PAGE_SIZE
    except ValueError:
        print(f"Erro ao converter endereço hexadecimal: {hex_address}")
        return None

def load_trace(file_path):
    """Carrega o trace do arquivo e retorna a sequência de números de página."""
    print(f"Carregando trace de: {file_path}")
    if not os.path.exists(file_path):
        print(f"ERRO: Arquivo de trace não encontrado em {file_path}. Verifique o caminho.")
        return []
    
    page_references = []
    i = 0
    with open(file_path, 'r') as f:
        for line in f:
            if(i>5000): 
                break
            line = line.strip()
            if line:
                # O formato é "31348900 W/R"
                page_num = address_to_page_number(line)
                if page_num is not None:
                    page_references.append(page_num)
            i = i +1
    print(f"Trace carregado com {len(page_references)} referências.")
    return page_references

# --- Implementação dos Algoritmos ---

def fifo_simulate(references, frame_size):
    """Simula o algoritmo FIFO (First-In, First-Out)."""
    frames = collections.deque(maxlen=frame_size)
    page_faults = 0
    
    for page in references:
        if page not in frames:
            page_faults += 1
            # Se a fila estiver cheia, o mais antigo (esquerda) é removido automaticamente pelo deque
            frames.append(page)
            
    return page_faults

def lru_simulate(references, frame_size):
    """Simula o algoritmo LRU (Least Recently Used)."""
    frames = collections.OrderedDict()
    page_faults = 0

    for page in references:
        if page not in frames:
            page_faults += 1
            if len(frames) == frame_size:
                # Remove o item mais antigo (LRU) - o primeiro inserido
                frames.popitem(last=False)
            
            # Adiciona a nova página (ou a página referenciada)
            frames[page] = None
        else:
            # Se a página for encontrada, move-a para o final (mais recentemente usada)
            frames.move_to_end(page)

    return page_faults

def optimal_simulate(references, frame_size):
    """Simula o algoritmo Ótimo (Optimal/Bélády). Requer olhar para o futuro."""
    frames = set()
    page_faults = 0
    
    for i, page in enumerate(references):
        if page not in frames:
            page_faults += 1
            if len(frames) == frame_size:
                # O frame a ser substituído
                replace_page = -1
                farthest_use = -1
                
                # Procura qual página no frame será usada mais tarde
                for frame_page in frames:
                    try:
                        # Posição da próxima ocorrência da página
                        next_use = references[i+1:].index(frame_page) + i + 1
                    except ValueError:
                        # A página não será mais usada (uso infinito)
                        next_use = float('inf') 

                    if next_use > farthest_use:
                        farthest_use = next_use
                        replace_page = frame_page
                        
                # Substitui a página encontrada
                frames.remove(replace_page)
            
            frames.add(page)
            
    return page_faults

def aging_simulate(references, frame_size, num_bits, interval):
    """
    Simula o algoritmo LRU Aproximado (Aging/Envelhecimento).
    Usa um registrador de N bits e um intervalo T para envelhecimento.
    """
    frames = {}  # {page_num: age_register}
    page_faults = 0
    instruction_count = 0
    
    # Máscara para garantir que apenas 'num_bits' sejam mantidos após o R-bit (MSB)
    mask = (1 << (num_bits - 1)) - 1 

    for page in references:
        instruction_count += 1
        
        # 1. Envelhecimento (Shift/Deslocamento)
        if instruction_count % interval == 0:
            new_frames = {}
            for p, age in frames.items():
                # Desloca 1 bit para a direita (divide por 2), simulando o envelhecimento
                new_frames[p] = age >> 1
            frames = new_frames
        
        # 2. Referência (Set R-bit)
        if page not in frames:
            page_faults += 1
            
            if len(frames) == frame_size:
                # Substituição: Encontra a página com o menor registrador de envelhecimento
                min_age_page = min(frames, key=frames.get)
                del frames[min_age_page]
            
            # Adiciona nova página, inicializando o registrador de idade com 1 (o R-bit)
            frames[page] = 1 << (num_bits - 1)
            
        else:
            # Page hit: Define o R-bit para 1, mantendo os bits de histórico (mascarando)
            # A nova idade é a idade anterior deslocada à esquerda, OR com o bit R.
            # No nosso modelo, o bit R é sempre o bit mais significativo (MSB).
            frames[page] = (frames[page] >> 1) | (1 << (num_bits - 1))
            
    return page_faults

# --- Função Principal de Execução ---

def run_simulations():
    """Executa todas as simulações e exibe os resultados."""
    references = load_trace(TRACE_FILE_PATH)
    
    if not references:
        print("\nNão há referências para simular. Verifique o arquivo de trace.")
        return

    # Tabela de resultados formatada
    print("\n" + "="*80)
    print("RESULTADOS DA SIMULAÇÃO DE SUBSTITUIÇÃO DE PÁGINAS")
    print("="*80)
    
    # Cabeçalho da tabela
    header = "{:<15} | {:<10} | {:<10} | {:<10} | {:<10}".format(
        "Frames (Quadros)", "FIFO", "LRU", "Ótimo", "Aging (8 bits)"
    )
    separator = "-" * 80
    print(header)
    print(separator)

    # Execução e exibição dos resultados
    for size in FRAME_SIZES:
        try:
            # 1. FIFO
            fifo_faults = fifo_simulate(references, size)
            
            # 2. LRU
            lru_faults = lru_simulate(references, size)
            
            # 3. Optimal (Ótimo)
            optimal_faults = optimal_simulate(references, size)
            
            # 4. Aging (LRU Aproximado)
            aging_faults = aging_simulate(references, size, BITS_FOR_AGING, AGING_INTERVAL)
            
            # Linha de resultado
            result_line = "{:<15} | {:<10} | {:<10} | {:<10} | {:<10}".format(
                size, fifo_faults, lru_faults, optimal_faults, aging_faults
            )
            print(result_line)
            
        except Exception as e:
            print(f"Ocorreu um erro na simulação com {size} frames: {e}")
            
    print("="*80)
    print(f"Total de Referências Processadas: {len(references)}")
    print(f"Configuração do Aging: {BITS_FOR_AGING} bits, Intervalo de {AGING_INTERVAL} refs.")
    print("="*80)

# Ponto de entrada do programa
if __name__ == "__main__":
    run_simulations()