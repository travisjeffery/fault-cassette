// Package cassette checks bounded deterministic synthetic workloads.
package cassette

import (
	"encoding/json"
	"errors"
	"io"
	"slices"
)

const Limit = 64

var tokens = []string{"retry", "accept", "skip"}

func Generate(seed uint32, length int) ([]string, error) {
	if length < 0 || length > Limit {
		return nil, errors.New("invalid length")
	}
	steps := make([]string, length)
	for i := range steps {
		seed = 1664525*seed + 1013904223
		steps[i] = tokens[seed%3]
	}
	return steps, nil
}
func valid(s []string) bool {
	if len(s) > Limit {
		return false
	}
	for _, v := range s {
		if !slices.Contains(tokens, v) {
			return false
		}
	}
	return true
}

type Workload func([]string) int
type Oracle func([]string) (expected int, conclusive bool)
type Result struct {
	Status           string
	Expected, Actual int
}

func Run(s []string, w Workload, o Oracle) (Result, error) {
	if !valid(s) || w == nil || o == nil {
		return Result{}, errors.New("invalid evaluation")
	}
	expected, ok := o(slices.Clone(s))
	actual := w(slices.Clone(s))
	status := "pass"
	if !ok {
		status = "inconclusive"
	} else if expected != actual {
		status = "failure"
	}
	return Result{status, expected, actual}, nil
}

type Evaluate func([]string) (Result, error)

func Reduce(s []string, eval Evaluate, budget int) ([]string, int, error) {
	if !valid(s) || eval == nil || budget < 0 || budget > Limit {
		return nil, 0, errors.New("invalid reduction")
	}
	r, err := eval(s)
	if err != nil {
		return nil, 0, err
	}
	if r.Status != "failure" {
		return nil, 0, errors.New("expected failing schedule")
	}
	attempts := 0
	for i := 0; i < len(s) && attempts < budget; {
		t := slices.Delete(slices.Clone(s), i, i+1)
		attempts++
		r, err = eval(t)
		if err != nil {
			return nil, attempts, err
		}
		if r.Status == "failure" {
			s = t
		} else {
			i++
		}
	}
	return s, attempts, nil
}

func Read(r io.Reader) ([]string, error) {
	data, err := io.ReadAll(io.LimitReader(r, 4097))
	if err != nil {
		return nil, err
	}
	var obj map[string]json.RawMessage
	bad := errors.New("invalid cassette")
	if len(data) > 4096 || json.Unmarshal(data, &obj) != nil || len(obj) != 2 || string(obj["schema"]) != "1" {
		return nil, bad
	}
	var s []string
	if json.Unmarshal(obj["steps"], &s) != nil || s == nil || !valid(s) {
		return nil, bad
	}
	return s, nil
}
func Write(w io.Writer, s []string) error {
	if !valid(s) {
		return errors.New("invalid schedule")
	}
	if s == nil {
		s = []string{}
	}
	return json.NewEncoder(w).Encode(struct {
		Schema int      `json:"schema"`
		Steps  []string `json:"steps"`
	}{1, s})
}
