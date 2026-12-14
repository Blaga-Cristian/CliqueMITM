/* Minimal Linux wall-time / RSS wrapper. Avoids counting the Python parent's
 * fork RSS as the child's measurement floor. Exit 124 indicates a timeout.
 * Usage: measure_process SECONDS EXEC [ARGS...] */
#define _GNU_SOURCE
#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/resource.h>
#include <sys/time.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
static volatile sig_atomic_t child_pid = 0, timed_out = 0;
static void handle_alarm(int sig) {
    (void)sig;
    timed_out = 1;
    if (child_pid > 0) kill(child_pid, SIGKILL);
}
int main(int argc, char **argv) {
    if (argc < 3) return 2;
    double seconds = atof(argv[1]);
    if (seconds <= 0) return 2;
    struct sigaction action = {0};
    action.sa_handler = handle_alarm;
    sigemptyset(&action.sa_mask);
    if (sigaction(SIGALRM, &action, NULL)) return 2;
    struct timespec start, end;
    clock_gettime(CLOCK_MONOTONIC, &start);
    pid_t pid = fork();
    if (pid < 0) return 2;
    if (pid == 0) {
        execvp(argv[2], argv+2);
        perror("execvp");
        _exit(127);
    }
    child_pid = pid;
    struct itimerval timer = {0};
    timer.it_value.tv_sec = (long)seconds;
    timer.it_value.tv_usec = (long)((seconds-(long)seconds)*1000000);
    setitimer(ITIMER_REAL, &timer, NULL);
    struct rusage usage;
    int status;
    pid_t r;
    do { r = wait4(pid, &status, 0, &usage); } while (r < 0 && errno == EINTR);
    child_pid=0;
    timer.it_value.tv_sec=timer.it_value.tv_usec=0;
    setitimer(ITIMER_REAL,&timer,NULL);
    clock_gettime(CLOCK_MONOTONIC,&end);
    if (r < 0) { perror("wait4"); return 2; }
    double ms=(end.tv_sec-start.tv_sec)*1000.0+(end.tv_nsec-start.tv_nsec)/1000000.0;
    double cpu_ms=1000.0*(usage.ru_utime.tv_sec+usage.ru_stime.tv_sec)+0.001*(usage.ru_utime.tv_usec+usage.ru_stime.tv_usec);
    fprintf(stderr,"MEASURE wall_ms=%.6f rss_kib=%ld timeout=%d cpu_ms=%.6f\n",ms,usage.ru_maxrss,(int)timed_out,cpu_ms);
    if (timed_out) return 124;
    if (WIFEXITED(status)) return WEXITSTATUS(status);
    if (WIFSIGNALED(status)) return 128+WTERMSIG(status);
    return 2;
}
