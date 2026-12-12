package cassette

import (
	"encoding/json"
	"errors"
	"os"
	"slices"
	"strconv"
	"strings"
	"testing"
)

func TestGoldens(t *testing.T) {
	data, e := os.ReadFile("testdata/seeds.json")
	if e != nil {
		t.Fatal(e)
	}
	var gold map[string]string
	if e = json.Unmarshal(data, &gold); e != nil {
		t.Fatal(e)
	}
	for k, v := range gold {
		seed, e := strconv.ParseUint(k, 10, 32)
		if e != nil {
			t.Fatal(e)
		}
		s, e := Generate(uint32(seed), 16)
		var got string
		for _, x := range s {
			got += x[:1]
		}
		if e != nil || got != v {
			t.Fatal(k, got, v, e)
		}
	}
	for _, n := range []int{-1, 65} {
		if _, e := Generate(0, n); e == nil {
			t.Fatal(n)
		}
	}
}
func TestBudget(t *testing.T) {
	s, _ := Generate(1, 16)
	for _, b := range []int{0, 1, 64} {
		calls := 0
		eval := func(x []string) (Result, error) {
			calls++
			status := "pass"
			if a := slices.Index(x, "accept"); a >= 0 && slices.Contains(x[:a], "retry") {
				status = "failure"
			}
			return Result{Status: status}, nil
		}
		got, n, e := Reduce(s, eval, b)
		want := s
		if b == 1 {
			want = s[1:]
		} else if b == 64 {
			want = []string{"retry", "accept"}
		}
		if e != nil || calls != n+1 || n != min(b, 16) || !slices.Equal(got, want) {
			t.Fatal(b, n, calls, got, e)
		}
	}
	for _, b := range []int{-1, 65} {
		if _, _, e := Reduce(s, func([]string) (Result, error) { t.Fatal("unexpected evaluation"); return Result{}, nil }, b); e == nil {
			t.Fatal(b)
		}
	}
	boom := errors.New("evaluation failed")
	if _, _, e := Reduce(s, func([]string) (Result, error) { return Result{}, boom }, 1); !errors.Is(e, boom) {
		t.Fatal(e)
	}
}
func TestEmptyRoundtrip(t *testing.T) {
	var buf strings.Builder
	if e := Write(&buf, nil); e != nil {
		t.Fatal(e)
	}
	s, e := Read(strings.NewReader(buf.String()))
	if e != nil || len(s) != 0 {
		t.Fatal(s, e)
	}
}
