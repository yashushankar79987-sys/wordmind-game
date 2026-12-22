#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <time.h>
#include <winsock2.h>

#ifdef _MSC_VER
#pragma comment(lib, "ws2_32.lib")
#endif

#define PORT 5000
#define MAX_TRIES 6

void drawHangman(int tries) {
    const char *stages[] = {
        "  +---+\n  |   |\n      |\n      |\n      |\n      |\n=========\n",
        "  +---+\n  |   |\n  O   |\n      |\n      |\n      |\n=========\n",
        "  +---+\n  |   |\n  O   |\n  |   |\n      |\n      |\n=========\n",
        "  +---+\n  |   |\n  O   |\n /|   |\n      |\n      |\n=========\n",
        "  +---+\n  |   |\n  O   |\n /|\\  |\n      |\n      |\n=========\n",
        "  +---+\n  |   |\n  O   |\n /|\\  |\n /    |\n      |\n=========\n",
        "  +---+\n  |   |\n  O   |\n /|\\  |\n / \\  |\n      |\n=========\n"
    };
    int idx = MAX_TRIES - tries;
    if (idx < 0) idx = 0;
    if (idx > MAX_TRIES) idx = MAX_TRIES;
    printf("%s", stages[idx]);
}

int ask_ml_backend(const char *pattern, const char *guessed, char *hint, int *conf, int *win_prob) {
    WSADATA wsa;
    SOCKET sock;
    struct sockaddr_in server;
    char message[128], buffer[128];

    *hint = '?';
    *conf = 0;
    *win_prob = 0;

    if (WSAStartup(MAKEWORD(2, 2), &wsa) != 0) return 0;

    sock = socket(AF_INET, SOCK_STREAM, 0);
    if (sock == INVALID_SOCKET) {
        WSACleanup();
        return 0;
    }

    DWORD timeout = 1500;
    setsockopt(sock, SOL_SOCKET, SO_RCVTIMEO, (const char *)&timeout, sizeof(timeout));
    setsockopt(sock, SOL_SOCKET, SO_SNDTIMEO, (const char *)&timeout, sizeof(timeout));

    server.sin_addr.s_addr = inet_addr("127.0.0.1");
    server.sin_family = AF_INET;
    server.sin_port = htons(PORT);

    if (connect(sock, (struct sockaddr *)&server, sizeof(server)) == SOCKET_ERROR) {
        closesocket(sock);
        WSACleanup();
        return 0;
    }

    snprintf(message, sizeof(message), "%s|%s", pattern, guessed);
    if (send(sock, message, (int)strlen(message), 0) == SOCKET_ERROR) {
        closesocket(sock);
        WSACleanup();
        return 0;
    }

    int total = 0;
    while (total < (int)sizeof(buffer) - 1) {
        int recv_size = recv(sock, buffer + total, (int)sizeof(buffer) - 1 - total, 0);
        if (recv_size <= 0) break;
        total += recv_size;
        buffer[total] = '\0';
        if (strchr(buffer, '\n') != NULL) break;
    }

    int ok = 0;
    if (total > 0) {
        char parsed_hint = '?';
        int parsed_conf = 0, parsed_prob = 0;
        if (sscanf(buffer, " %c|%d|%d", &parsed_hint, &parsed_conf, &parsed_prob) == 3) {
            *hint = parsed_hint;
            *conf = parsed_conf;
            *win_prob = parsed_prob;
            ok = 1;
        }
    }

    closesocket(sock);
    WSACleanup();
    return ok;
}

int main() {
    const char *word_bank[] = {"ALGORITHM", "COMPILER", "DATABASE", "FIREWALL", "KERNEL", "NETWORK", "POINTER", "PYTHON", "SERVER", "SYNTAX"};
    int num_words = (int)(sizeof(word_bank) / sizeof(word_bank[0]));

    srand((unsigned int)time(NULL));
    const char *secret = word_bank[rand() % num_words];
    int len = (int)strlen(secret);

    char pattern[50];
    char guessed[30] = "";
    int g_count = 0;
    int tries = MAX_TRIES;

    if (len >= (int)sizeof(pattern)) {
        fprintf(stderr, "Secret word exceeds pattern buffer.\n");
        return 1;
    }

    for (int i = 0; i < len; i++) pattern[i] = '_';
    pattern[len] = '\0';

    while (tries > 0) {
        system("cls");
        printf("=== WORDMIND (C Frontend + Python ML Backend) ===\n\n");
        drawHangman(tries);

        printf("Word: ");
        for (int i = 0; i < len; i++) printf("%c ", pattern[i]);
        printf("\nGuessed: %s | Tries left: %d\n", guessed[0] ? guessed : "(none)", tries);

        if (strcmp(pattern, secret) == 0) {
            printf("\nYOU WIN! The word was %s.\n", secret);
            return 0;
        }

        // Query ML Backend
        char ai_hint = '?';
        int ai_conf = 0, win_prob = 0;
        int online = ask_ml_backend(pattern, guessed, &ai_hint, &ai_conf, &win_prob);

        if (online && ai_hint != '?') {
            printf("[ML Assistant] Suggested Next Letter: '%c' (%d%% confidence) | Est. Win Chance: %d%%\n", ai_hint, ai_conf, win_prob);
        } else if (online) {
            printf("[ML Assistant] No remaining letter suggestion (Est. Win Chance: %d%%)\n", win_prob);
        } else {
            printf("[ML Assistant] Offline (Make sure ml_backend.py is running!)\n");
        }

        printf("\nEnter a letter: ");
        int ch = getchar();
        while (ch == '\n' || ch == '\r' || ch == ' ' || ch == '\t') {
            ch = getchar();
        }
        if (ch == EOF) {
            printf("\nInput ended. Exiting.\n");
            return 0;
        }
        int extra;
        while ((extra = getchar()) != '\n' && extra != EOF) {}

        if (!isalpha((unsigned char)ch)) {
            continue;
        }

        char guess = (char)toupper((unsigned char)ch);
        if (strchr(guessed, guess) != NULL) {
            continue;
        }
        if (g_count < (int)sizeof(guessed) - 1) {
            guessed[g_count++] = guess;
            guessed[g_count] = '\0';
        }

        int found = 0;
        for (int i = 0; i < len; i++) {
            if (secret[i] == guess) {
                pattern[i] = guess;
                found = 1;
            }
        }
        if (!found) tries--;
    }

    system("cls");
    drawHangman(0);
    printf("Word: ");
    for (int i = 0; i < len; i++) printf("%c ", pattern[i]);
    printf("\nGAME OVER! The word was: %s\n", secret);
    return 0;
}