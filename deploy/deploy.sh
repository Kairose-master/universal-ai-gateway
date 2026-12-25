#!/usr/bin/env bash
set -euo pipefail

usage() {
    echo 'DRY RUN: usage: deploy/deploy.sh REGISTRY[/NAMESPACE]'
    exit 2
}

registry_re='^[a-z0-9][a-z0-9.:-]*(/[a-z0-9][a-z0-9._-]*)*$'
tag_re='^[a-z0-9][a-z0-9._-]{0,127}$'
remote_re='^[a-z0-9][a-z0-9.:-]*(/[a-z0-9][a-z0-9._-]*)+:[a-z0-9][a-z0-9._-]*$'

registry=''
rollback_tag=previous
rollback_seen=0

while [[ $# -gt 0 ]]; do
    case $1 in
        --rollback-tag)
            if [[ $rollback_seen -ne 0 || $# -lt 2 ]]; then
                usage
            fi
            if [[ ! $2 =~ $tag_re ]]; then
                usage
            fi
            rollback_tag=$2
            rollback_seen=1
            shift 2
            ;;
        *)
            if [[ -n $registry || $1 == -* ]]; then
                usage
            fi
            registry=$1
            shift
            ;;
    esac
done

if [[ -z $registry || ! $registry =~ $registry_re ]]; then
    usage
fi

image=kakao-gateway-builder:local
remote_image="$registry/$image"
if [[ ! $remote_image =~ $remote_re ]]; then
    usage
fi

container=kakao-gateway-builder
echo "DRY RUN: image name ok $remote_image"
echo "DRY RUN: docker build -f deploy/Dockerfile -t $image ."
echo "DRY RUN: docker tag $image $remote_image"
echo "DRY RUN: docker push $remote_image"
echo "DRY RUN: 1 docker build -f deploy/Dockerfile -t $image ."
echo "DRY RUN: 2 docker tag $image $remote_image"
echo "DRY RUN: 3 docker push $remote_image"
echo "DRY RUN: 4 docker run --rm --name $container -p 127.0.0.1:8765:8765 --mount \"type=bind,src=\${TOKEN_TABLE:?},dst=/run/gateway-tokens.json,readonly\" -e GATEWAY_CONNECTION_TOKEN=/run/gateway-tokens.json $remote_image"
echo "DRY RUN: 5 docker logs $container"
echo "DRY RUN: 6 docker tag $registry/kakao-gateway-builder:$rollback_tag $remote_image"
