package main

import (
	"encoding/json"
	"reflect"
	"strings"
	"testing"
	"time"

	api "github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginapi"
)

func TestRegionalIdentity(t *testing.T) {
	if !reflect.DeepEqual(quotaDescription().SupportedProviders, providerIDs()) {
		t.Fatal("quota providers")
	}
	ids := map[string]bool{}
	for _, spec := range sites {
		for _, team := range []string{"", "team-a", "team-b"} {
			c := testAccount(t)
			c.Site = spec.ID
			c.EnterpriseID = team
			c.UID = "same"
			c.Refresh = "initial"
			a := authFor(c)
			if ids[a.ID] || !strings.HasPrefix(a.ID, spec.ID+"-") || a.Provider != spec.ID || a.Attributes["auth_provider"] != spec.ID {
				t.Fatal("credential collision or wrong region")
			}
			ids[a.ID] = true
			p := parseAuth(api.AuthParseRequest{Provider: spec.ID, FileName: a.FileName, RawJSON: a.StorageJSON})
			if !p.Handled || p.Auth.ID != a.ID || p.Auth.Metadata["type"] != spec.ID || p.Auth.Metadata["oauth_provider"] != spec.ID {
				t.Fatal("round trip")
			}
			senderModels := &fakeSender{reply: func(req api.HTTPRequest) (api.HTTPResponse, error) {
				return jsonReply(200, `{"code":0,"data":{"agents":[{"name":"cli","models":["demo"]}],"models":[{"id":"demo"}]}}`), nil
			}}
			m, err := modelsForAuth(api.AuthModelRequest{AuthProvider: spec.ID, StorageJSON: a.StorageJSON}, senderModels)
			if err != nil || m.Provider != spec.ID || len(m.Models) != 1 || m.Models[0].Type != spec.ID || m.Models[0].OwnedBy != spec.ID {
				t.Fatal("model routing", err)
			}
			sender := &fakeSender{reply: func(req api.HTTPRequest) (api.HTTPResponse, error) {
				if !strings.HasPrefix(req.URL, spec.Endpoint+"/") {
					t.Fatal("wrong zone")
				}
				return jsonReply(200, `{"code":0,"data":{"accessToken":"fresh","refreshToken":"next","expiresIn":3600}}`), nil
			}}
			r, e := refreshCredential(api.AuthRefreshRequest{AuthID: a.ID, AuthProvider: spec.ID, StorageJSON: a.StorageJSON, Metadata: a.Metadata}, sender)
			if e != nil || r.Auth.Provider != spec.ID || r.Auth.ID != a.ID || r.Auth.Metadata["refresh_token"] != "next" || r.Auth.Attributes["refresh_interval"] == "" {
				t.Fatal("rotation", e)
			}
		}
	}
}
func TestRegionMismatchFailsClosed(t *testing.T) {
	s := &fakeSender{reply: func(api.HTTPRequest) (api.HTTPResponse, error) {
		t.Fatal("unexpected network")
		return api.HTTPResponse{}, nil
	}}
	for _, pair := range [][2]string{{cnProvider, globalProvider}, {globalProvider, cnProvider}} {
		c := testAccount(t)
		c.Site = pair[0]
		c.Expires = time.Now().Add(time.Hour).UnixMilli()
		c.bindRegion()
		raw, _ := json.Marshal(c)
		wrong := pair[1]
		if parseAuth(api.AuthParseRequest{Provider: wrong, RawJSON: raw}).Handled {
			t.Fatal("cross-region parse")
		}
		if _, err := modelsForAuth(api.AuthModelRequest{AuthProvider: wrong, StorageJSON: raw}, s); err == nil {
			t.Fatal("models")
		}
		if _, err := quotaFetch(api.QuotaFetchRequest{Provider: wrong, StorageJSON: raw}, s); err == nil {
			t.Fatal("quota")
		}
		if _, err := refreshCredential(api.AuthRefreshRequest{AuthProvider: wrong, StorageJSON: raw}, s); err == nil {
			t.Fatal("refresh")
		}
		if _, err := prepareRequest(api.ExecutorRequest{AuthProvider: wrong, StorageJSON: raw, Model: "demo"}, s); err == nil {
			t.Fatal("execution")
		}
		c.OAuthProvider = wrong
		raw, _ = json.Marshal(c)
		if parseAuth(api.AuthParseRequest{RawJSON: raw}).Handled {
			t.Fatal("conflicting OAuth provider")
		}
		c.OAuthProvider = c.Site
		c.Disabled = true
		c.Prefix = "region"
		c.Proxy = "http://proxy.example"
		raw, _ = json.Marshal(c)
		p := parseAuth(api.AuthParseRequest{RawJSON: raw})
		if !p.Handled || !p.Auth.Disabled || p.Auth.Prefix != c.Prefix || p.Auth.ProxyURL != c.Proxy || !p.Auth.NextRefreshAfter.IsZero() {
			t.Fatal("management fields")
		}
	}
}
