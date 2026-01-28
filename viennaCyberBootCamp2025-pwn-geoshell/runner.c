#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
#include <signal.h>

#define MAX_MEM_SIZE 160

void handle_alarm(int sig) {
    fprintf(stderr, "Execution timed out\n");
    exit(1);
}


int main(int argc, char *argv[]) {
    // Disable input and output buffering
    setbuf(stdin, NULL);
    setbuf(stdout, NULL);
    setbuf(stderr, NULL);

    alarm(5);

    signal(SIGALRM, handle_alarm);
    
    // Check if the program is run with the correct number of arguments
    if (argc != 2) {
        fprintf(stderr, "Usage: %s <file>\n", argv[0]);
        return 1;
    }

    // Open the file specified in the command line argument
    int fd = open(argv[1], O_RDONLY);
    if (fd < 0) {
        perror("open failed");
        return 1;
    }


    // Allocate memory for coordinates
    size_t mem_size = MAX_MEM_SIZE;
    void *coords = mmap(NULL, mem_size, PROT_READ | PROT_WRITE | PROT_EXEC, MAP_ANONYMOUS | MAP_PRIVATE, -1, 0);
    if (coords == MAP_FAILED) {
        perror("mmap failed");
        return 1;
    }

    // Read up to 160 bytes into coords
    if (read(fd, coords, MAX_MEM_SIZE) < 0) {
        perror("read failed");
        munmap(coords, mem_size);
        return 1;
    }

    // Close the file descriptor
    close(fd);

    // Jump to the memory location of coords and execute it
    void (*func)() = (void (*)())coords;
    func();
    
    // Clean up
    munmap(coords, mem_size);
    return 0;
}
