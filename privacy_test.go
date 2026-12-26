package main

import (
	"github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginapi"
	"testing"
)

func TestRejectCrossOriginLogin(t *testing.T) {
	for _, u := range []string{"http://copilot.tencent.com/", "https://other.example/", "https://user@copilot.tencent.com/"} {
		if _, err := signInPage(u, "https://copilot.tencent.com"); err == nil {
			t.Fatal(u)
		}
	}
}
func TestUnknownQuotaIsNotZero(t *testing.T) {
	for _, status := range []int{200, 403} {
		sender := &fakeSender{reply: func(pluginapi.HTTPRequest) (pluginapi.HTTPResponse, error) {
			return jsonReply(status, `{"code":0,"data":{}}`), nil
		}}
		out, err := quotaFetch(pluginapi.QuotaFetchRequest{StorageJSON: testCredential(sites[0].ID)}, sender)
		if err == nil || len(out.Groups) != 0 {
			t.Fatal(status, out)
		}
	}
}
