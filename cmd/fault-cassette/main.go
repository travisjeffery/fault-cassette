package main

import (
	"errors"
	"flag"
	"fmt"
	c "github.com/travisjeffery/fault-cassette"
	"os"
	"os/signal"
	"strconv"
	"syscall"
)

func oracle(s []string) (int, bool) {
	for _, v := range s {
		if v == "accept" {
			return 1, true
		}
	}
	return 0, false
}
func workload(broken bool) c.Workload {
	return func(s []string) int {
		writes := 0
		for _, v := range s {
			if v == "accept" {
				return writes + 1
			}
			if broken && v == "retry" {
				writes++
			}
		}
		return writes
	}
}
func execute(args []string) (int, error) {
	if len(args) == 0 || (args[0] != "healthy" && args[0] != "broken" && args[0] != "fixed") {
		return 2, errors.New("usage: fault-cassette healthy|broken|fixed [--seed N | --replay FILE] [--reduce-to FILE]")
	}
	fs := flag.NewFlagSet("fault-cassette", flag.ContinueOnError)
	seed := fs.String("seed", "1", "unsigned 32-bit decimal seed")
	replay := fs.String("replay", "", "cassette file")
	out := fs.String("reduce-to", "", "new reduced cassette")
	if err := fs.Parse(args[1:]); err != nil {
		return 2, err
	}
	set := map[string]bool{}
	fs.Visit(func(f *flag.Flag) { set[f.Name] = true })
	n, parseErr := strconv.ParseInt(*seed, 10, 64)
	if fs.NArg() != 0 || parseErr != nil || n < 0 || n > 4294967295 || (set["seed"] && set["replay"]) {
		return 2, errors.New("invalid arguments")
	}
	var s []string
	var err error
	if set["replay"] {
		f, e := os.Open(*replay)
		if e != nil {
			return 2, e
		}
		defer f.Close()
		s, err = c.Read(f)
	} else {
		s, err = c.Generate(uint32(n), 16)
	}
	if err != nil {
		return 2, err
	}
	eval := func(s []string) (c.Result, error) { return c.Run(s, workload(args[0] == "broken"), oracle) }
	if set["reduce-to"] {
		var attempts int
		s, attempts, err = c.Reduce(s, eval, c.Limit)
		if err != nil {
			return 2, err
		}
		f, e := os.OpenFile(*out, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
		if e != nil {
			return 2, e
		}
		e = c.Write(f, s)
		closeErr := f.Close()
		if err = errors.Join(e, closeErr); err != nil {
			return 2, err
		}
		if _, err := fmt.Println("deletion trials:", attempts); err != nil {
			return 2, err
		}
	}
	r, err := eval(s)
	if err != nil {
		return 2, err
	}
	if r.Status == "inconclusive" {
		if _, err := fmt.Println("inconclusive expected: None actual:", r.Actual); err != nil {
			return 2, err
		}
		return 3, nil
	}
	if _, err := fmt.Printf("%s expected: %d actual: %d\n", r.Status, r.Expected, r.Actual); err != nil {
		return 2, err
	}
	if r.Status == "failure" {
		return 1, nil
	}
	return 0, nil
}
func main() {
	// Treat a closed output pipe like any other failed verdict write.
	signal.Ignore(syscall.SIGPIPE)
	status, err := execute(os.Args[1:])
	if err != nil {
		fmt.Fprintln(os.Stderr, "harness error:", err)
	}
	os.Exit(status)
}
