import threading
import time
import heapq
import random

def interrupcao_teclado():
    time.sleep(random.uniform(0.5, 2.0))
    print("Interrupção teclado tratada.")

def interrupcao_disco():
    time.sleep(random.uniform(1.0, 3.0))
    print("Interrupção disco tratada.")
    
def interrupcao_software():
    time.sleep(random.uniform(1.0, 3.0))
    print("Interrupção software tratada.")
    
class SistemaOperacional:
    def __init__(self):
        
        self.vetor_interrupcoes = {1: interrupcao_teclado, #menor o número maior prioridade
                                   2: interrupcao_disco, 
                                   3: interrupcao_software}
        
        self.tabela_nome_prioridade = {"teclado": 1, "disco": 2, "software": 3}
        
        self.lock_fila = threading.Lock()
        
        self.status_so = threading.Event() #sinalizador para acordar o kernel do so
        
        self.fila_prioridade_interrupcoes = []
        
        self.id_fila = 0 #para garantir que cada tupla na fila sejam diferentes, pra desempate caso prioridades iiguais
        
        self.sistema_ativo = True
    
                        
    def processar_pacote(self, tipo_interrupcao): # 1,2,3
    
        handler = self.vetor_interrupcoes.get(tipo_interrupcao)
            
        if handler:
            handler() #handler executa as funcoes para tratar a interrupcao
        else: 
            print(f"ERRO: Nenhum tratador para {tipo_interrupcao}")

        
    def solicitar_interrupcao(self, tipo_interrupcao, evento_retorno):
        
        prioridade = self.tabela_nome_prioridade[tipo_interrupcao]
        
        with self.lock_fila:
            self.id_fila+=1
        id_fila = self.id_fila
        
        pacote = (prioridade, tipo_interrupcao, id_fila, evento_retorno)
        
        with self.lock_fila:
            #a funcao heap ela ordena os elementos do menor para o maior, em relacao ao primeiro indice da tupla(no caso de 'pacote' -> prioridade)
            heapq.heappush(self.fila_prioridade_interrupcoes, pacote)
            #acorda a thread das interrupcoes do kernel
            self.status_so.set()
            
    
    def thread_kernel_interrupcoes(self): #simula o loop de controle do so, quem pode terminar e quem deve esperar
        
        while self.sistema_ativo:
            #o kernel dorme até alguem chamar .set() no solicitar_interrupcao()
            self.status_so.wait()
            
            #alguem chamou 
            pacote_para_processar = None
            
            with self.lock_fila:
                if self.fila_prioridade_interrupcoes: #fila cheia
                    print(f"fila interrupcoes:{self.fila_prioridade_interrupcoes}\n")
                    prioridade, tipo, id_fila, evento_para_acordar = heapq.heappop(self.fila_prioridade_interrupcoes)
                    print(f"fila interrupcoes depois do pop:{self.fila_prioridade_interrupcoes}\n")
                    pacote_para_processar = (prioridade, tipo, id_fila, evento_para_acordar)

                    if not self.fila_prioridade_interrupcoes:
                        #desliga o sinal para o kernel dormir na proxima volta
                        self.status_so.clear()
                else:
                    self.status_so.clear() #volta a dormir
                    
            #processamento
            #fora do lock_fila os outros processos podem enfileirar novas interrucoes
            if pacote_para_processar:
                prioridade, tipo, id_fila, evento_para_acordar = pacote_para_processar
                self.processar_pacote(prioridade)
                #da o retorno para o processo principal 
                evento_para_acordar.set()
                        

class Processo(threading.Thread): #classe processo herdando metodos de threading
    def __init__(self, pid, so):
        super().__init__()
        self.pid = pid
        self.so = so
        self.running = True
        
    def run(self):
        print(f"Processo {self.pid} iniciado")
        
        for i in range(3):
            time.sleep(random.uniform(0.5, 2))
            
            tipo_interrupcao = random.choice(["teclado", "disco", "software"]) #encontrou uma interrupcao
            
            evento_bloqueio = threading.Event() # cria um evento(interrupcao)
                
            #cria uma thread para executar para tratar a interrupcao, o processo atual para e espera no .wait()
            thread_so = threading.Thread(target=self.so.solicitar_interrupcao, args=(tipo_interrupcao, evento_bloqueio))
            thread_so.start()
            evento_bloqueio.wait()
            
            print(f"Processo {self.pid} desbloqueado. retomando Execução.\n")
        print(f"Processo {self.pid} finalizado.")
            


if __name__ == "__main__":
    
    meu_sistemaOperacional = SistemaOperacional()
    
    thread_kernel = threading.Thread(target=meu_sistemaOperacional.thread_kernel_interrupcoes, daemon=True)
    #cria a thread do so que vai tratar interrupcoes
    thread_kernel.start()
    
    p1 = Processo(pid = 101, so = meu_sistemaOperacional)
    p2 = Processo(pid = 102, so = meu_sistemaOperacional)
    p3 = Processo(pid = 103, so = meu_sistemaOperacional)
    p4 = Processo(pid = 104, so = meu_sistemaOperacional)
    
    p1.start()
    p2.start()
    p3.start()
    p4.start()
    
    p1.join()#espera até a thread terminar
    p2.join()
    p3.join()
    p4.join()
    print("Simulação Encerrada.")
            
            
            