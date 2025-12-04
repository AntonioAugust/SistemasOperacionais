#include<iostream>
#include<fstream>
#include<cmath>
#include<cstdlib>
#include<string>
#include<vector>
#include<list>
#include<algorithm>



using namespace std;

int tranformar_hexadecimal(string endereco_hex){
    int numero_decimal = 0;
    size_t endptr;
    numero_decimal = std::stoi(endereco_hex, &endptr, 16);
    return numero_decimal;
}

std::vector<int> parsing(int tam_entrada){

    int i=0;
    string myText;
    int numero_pagina;
    vector<int> tabela_paginas;

    ifstream MyReadFile("entradas_de_enderecos.txt"); //abre file
    if (!MyReadFile.is_open()) {
        cerr << "ERRO: Nao foi possivel abrir o arquivo 'entradas_de_enderecos.txt'" << endl;
        cerr << "Verifique se o arquivo esta na mesma pasta do executavel." << endl;
        return tabela_paginas; 
    }

    while(i<tam_entrada && std::getline(MyReadFile, myText)){ 
        
        if (myText.length() > 8) {
            myText = myText.substr(0, 8); // Pega a sub-string do índice 0 até o 8
        }

        int numero_decimal = tranformar_hexadecimal(myText);

        numero_pagina = numero_decimal / 4096;

        tabela_paginas.push_back(numero_pagina);

        //cout << "endereco: " << myText << endl;
        //out << "numero decimal do endereco:" << numero_decimal  << endl;

        i++;
    }

    MyReadFile.close(); //fecha file
    return tabela_paginas;

}

int fifo(vector<int>tabela_paginas, size_t tam_frame){       
    int page_faults=0;
    std::list<int>frame_memoria;
    
    for(int endereco : tabela_paginas){
        int flag=0;
        for(int frame : frame_memoria){
            if (endereco == frame) flag++;
        }
        if(flag == 0 && frame_memoria.size() == tam_frame){
            frame_memoria.push_back(endereco);
            frame_memoria.pop_front();
            page_faults++;
        }else if(flag == 0){
            frame_memoria.push_back(endereco);
            page_faults++;
        }
    }
    return page_faults;
}

int lru(vector<int>tabela_paginas, size_t tam_frame){
    int page_faults=0;

    std::list<int>frame_memoria;

    for(int i = 0; i<tabela_paginas.size(); i++){
        int pagina_atual = tabela_paginas[i];
        
        auto it = std::find(frame_memoria.begin(), frame_memoria.end(), pagina_atual); //find retorna um iterador para valor da pagina atual, ou um iterador par o fim
        
        if(it != frame_memoria.end()){
            //hit
            //.splice() move o elemento apontado por (it) para o final da fila
            frame_memoria.splice(frame_memoria.end(), frame_memoria, it);
        }
        else{    
            //page fault      
            if(frame_memoria.size() == tam_frame){
                frame_memoria.pop_front();
            }
            frame_memoria.push_back(pagina_atual);
            page_faults++;
        }
    }
    return page_faults;
}

int otimo(const vector<int>& tabela_paginas, size_t tam_frame) {
    int page_faults = 0;
    std::vector<int> frame_memoria; 

    for (int i = 0; i < tabela_paginas.size(); i++) {
        int pagina_atual = tabela_paginas[i];

        auto it = std::find(frame_memoria.begin(), frame_memoria.end(), pagina_atual);

        if (it != frame_memoria.end()) {
            //hit
            continue; 
        }

        page_faults++;

        if (frame_memoria.size() < tam_frame) {
            frame_memoria.push_back(pagina_atual);
        } 
        else {
            int indice_vitima = -1;
            int maior_distancia = -1;

            // testar cada página que está atualmente nos frames, para encontrar um indice vitima
            for (int k = 0; k < frame_memoria.size(); k++) {
                int pagina_no_frame = frame_memoria[k];
                int distancia_proxima_ocorrencia = -1;
                // iterar na tabela de paginas para encontrar a distancia do proximo aparecimento da pgina
                for (int j = i + 1; j < tabela_paginas.size(); j++) {
                    if (tabela_paginas[j] == pagina_no_frame) {
                        distancia_proxima_ocorrencia = j;
                        break;
                    }
                }
                // a página nunca mais vai ser usada
                if (distancia_proxima_ocorrencia == -1) {
                    indice_vitima = k;
                    break;
                }
                if (distancia_proxima_ocorrencia > maior_distancia) {
                    maior_distancia = distancia_proxima_ocorrencia;
                    indice_vitima = k;
                }
            }
            //para garantir uma vitima caso nao seja encontrada
            if (indice_vitima == -1) indice_vitima = 0;

            frame_memoria[indice_vitima] = pagina_atual;
        }
    }

    return page_faults;
}


int main(){

    vector<int>tabela_paginas;
    tabela_paginas = parsing(50);

    // Itera sobre o vetor que foi retornado e imprime os valores
    for (int endereco : tabela_paginas) {
        cout << endereco << endl;
    }

    cout << "Total de enderecos lidos: " << tabela_paginas.size() << endl;

    cout << "Page faults do Fifo: " << fifo(tabela_paginas, (size_t)3) << endl;

    cout << "Page faults do LRU:" << lru(tabela_paginas, (size_t)3) << endl;



    return 0;
}